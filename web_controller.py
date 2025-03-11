"""
FastAPI Web Control for Premiere Marker Generator - Real Progress Bars

- No file-upload logic (local only).
- Browsing local directories at /browse.
- Type a folder path or pick from the browser.
- Show progress bars instead of raw JSON for each .mp4 being processed.
"""

import os
import threading
import time
from fastapi import FastAPI, Form, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# Import your existing logic
from core.metadata import get_media_metadata
from gui.folder_processor import PipelineProcessWrapper
from utils.motion_file_manager import load_motion_data
from utils.file_utils import frames_to_hhmmss
from core.xml.generator import create_timeline_xml, prettify

# ------------------- Global State -------------------
processing_jobs = {}   # {video_path: PipelineProcessWrapper}
progress_info = {}     # {video_path: {"progress": int, "fps": float}}
results = {}           # {video_path: motion data}
video_metadata = {}    # {video_path: metadata dict}
video_files = []       # list of server-side file paths

from threading import Lock
jobs_lock = Lock()

app = FastAPI()

# Optional: if you have a 'static' folder with CSS/JS
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# ------------------- Root UI Page -------------------
@app.get("/", response_class=HTMLResponse)
async def root():
    """
    Main HTML page with:
      - Link to /browse for server-side folder navigation
      - Manual typed folder path
      - Buttons to stop, generate XML
      - A dynamic progress container that shows real progress bars for each .mp4
    """
    html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>Premiere Marker Generator - Web Control</title>
    <style>
        body {
            font-family: Arial, sans-serif; 
            background-color: #222; 
            color: #eee; 
            margin: 0; 
            padding: 0;
        }
        .container {
            max-width: 800px; 
            margin: 30px auto; 
            padding: 20px; 
            background: #333; 
            border-radius: 8px;
        }
        h1, h2, h3 {
            margin-top: 0;
            color: #60afff;
        }
        label, input, button {
            display: inline-block;
            margin-bottom: 8px;
        }
        input[type="text"] {
            width: 400px;
            padding: 4px;
            margin-right: 6px;
        }
        button {
            padding: 6px 12px;
            background: #555;
            border: 1px solid #888;
            color: #fff;
            cursor: pointer;
            border-radius: 4px;
        }
        button:hover {
            background: #666;
        }
        .flex-row {
            display: flex;
            flex-direction: row;
            gap: 10px;
            align-items: center;
            margin-bottom: 12px;
        }
        a {
            color: #60afff;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
        .progress-container {
            background: #444; 
            padding: 10px; 
            border-radius: 4px; 
            min-height: 100px;
        }
        .progressRow {
            margin-bottom: 10px;
        }
        .progressRow span {
            margin-right: 8px;
            font-size: 0.95em;
        }
        progress {
            vertical-align: middle;
            margin-right: 8px;
        }
    </style>
</head>
<body>
<div class="container">
    <h1>Premiere Marker Generator - Web Control</h1>

    <p><strong>Browse local directories on the server:</strong> 
       <a href="/browse" target="_blank">Click to open folder browser</a>
    </p>

    <h2>Type Folder Path (Server-based)</h2>
    <div class="flex-row">
      <form action="/select_folder" method="post" id="folderForm" onsubmit="return false;">
        <label for="folder">Folder Path:</label>
        <input type="text" id="folder" name="folder" placeholder="C:\\path\\to\\folder" />
        <button type="button" onclick="startFolder()">Start Processing</button>
      </form>
    </div>

    <div class="flex-row">
      <button onclick="stopProcessing()">Stop Processing</button>
      <button onclick="generateXML()">Generate XML</button>
    </div>

    <h3>Processing Progress:</h3>
    <div class="progress-container" id="progressBox">
        <!-- We'll dynamically insert progress bars here -->
    </div>
</div>

<script>
async function startFolder() {
    const folderValue = document.getElementById("folder").value.trim();
    if (!folderValue) {
        alert("Please enter a folder path first!");
        return;
    }
    const formData = new FormData();
    formData.append("folder", folderValue);
    const resp = await fetch("/select_folder", {
        method: "POST",
        body: formData
    });
    const html = await resp.text();
    document.documentElement.innerHTML = html;
}

async function stopProcessing() {
    const resp = await fetch('/stop_processing', {method: 'POST'});
    const html = await resp.text();
    document.documentElement.innerHTML = html;
}

async function generateXML() {
    const resp = await fetch('/generate_xml', {method: 'POST'});
    const html = await resp.text();
    document.documentElement.innerHTML = html;
}

async function pollProgress() {
    try {
        const response = await fetch('/progress');
        const data = await response.json();
        const progressBox = document.getElementById('progressBox');
        if (!progressBox) return; // If user left the main page, do nothing

        // Clear old content
        progressBox.innerHTML = '';

        const progressData = data.progress;
        const videoPaths = Object.keys(progressData);

        if (videoPaths.length === 0) {
            progressBox.innerHTML = '<p>No active videos in progress.</p>';
            return;
        }

        for (const vp of videoPaths) {
            const info = progressData[vp];
            const pRow = document.createElement('div');
            pRow.classList.add('progressRow');

            // File name label
            const nameSpan = document.createElement('span');
            nameSpan.textContent = vp;
            pRow.appendChild(nameSpan);

            // HTML progress bar
            const progressEl = document.createElement('progress');
            progressEl.max = 100;
            progressEl.value = info.progress;
            pRow.appendChild(progressEl);

            // Extra text with percentage and FPS
            const fpsSpan = document.createElement('span');
            fpsSpan.textContent = `${info.progress}% - ${info.fps.toFixed(2)} fps`;
            pRow.appendChild(fpsSpan);

            progressBox.appendChild(pRow);
        }
    } catch(e) {
        // If there's an error or user left the page, ignore
    }
}
setInterval(pollProgress, 1000);
</script>

</body>
</html>
"""
    return HTMLResponse(content=html_content)

# -------------------
# Directory Browser
# -------------------
@app.get("/browse", response_class=HTMLResponse)
async def browse(path: str = Query(default=None)):
    """
    Server-side directory browser returning an HTML page listing subfolders 
    and .mp4 files. The user can click "Select This Folder" to call /select_folder.
    """
    if path is None or path.strip() == "":
        path = os.path.abspath(os.path.join(os.getcwd(), ".."))  # example default

    path = os.path.abspath(path)

    if not os.path.isdir(path):
        return HTMLResponse(
            f"<h1>Invalid directory: {path}</h1><p><a href='/'>Return to main page</a></p>",
            status_code=400
        )

    entries = []
    try:
        with os.scandir(path) as it:
            for entry in it:
                if entry.is_dir():
                    entries.append((entry.name, True))
                elif entry.is_file() and entry.name.lower().endswith(".mp4"):
                    entries.append((entry.name, False))
    except PermissionError:
        return HTMLResponse(
            f"<h1>Permission denied: {path}</h1><p><a href='/'>Return to main page</a></p>",
            status_code=403
        )

    entries.sort(key=lambda x: (not x[1], x[0].lower()))
    parent_dir = os.path.abspath(os.path.join(path, ".."))
    parent_link = f"/browse?path={parent_dir}"

    html = f"""
<html>
<head>
  <title>Browse - {path}</title>
  <style>
    body {{
      background-color: #222; color: #eee;
      font-family: Arial, sans-serif; margin: 0; padding: 0;
    }}
    .container {{
      max-width: 800px; margin: 20px auto; padding: 20px; background: #333; border-radius: 8px;
    }}
    a {{
      color: #60afff; text-decoration: none;
    }}
    a:hover {{
      text-decoration: underline;
    }}
    button {{
      padding: 6px 12px;
      background: #555;
      border: 1px solid #888;
      color: #fff;
      cursor: pointer;
      border-radius: 4px;
    }}
    button:hover {{
      background: #666;
    }}
    .item {{
      margin-bottom: 4px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Server-Side Directory Browser</h1>
    <p>Current directory: <strong>{path}</strong></p>
    <p><a href="{parent_link}">Go up one level</a> | <a href="/">Return to main page</a></p>

    <form action="/select_folder" method="post" style="margin-bottom:20px;">
      <input type="hidden" name="folder" value="{path}" />
      <button type="submit">Select This Folder</button>
    </form>
    
    <hr/>
    <h3>Subdirectories / .mp4 files:</h3>
    <ul>
"""
    for name, is_dir in entries:
        full_path = os.path.join(path, name)
        if is_dir:
            link = f"/browse?path={full_path}"
            html += f'<li class="item">[DIR] <a href="{link}">{name}</a></li>'
        else:
            html += f'<li class="item">{name}</li>'
    html += """
    </ul>
  </div>
</body>
</html>
"""
    return HTMLResponse(html)

# -------------------
# /select_folder
# -------------------
@app.post("/select_folder", response_class=HTMLResponse)
async def select_folder(folder: str = Form(...)):
    global video_files, video_metadata, processing_jobs, progress_info, results
    if not os.path.isdir(folder):
        return HTMLResponse(
            f"<h1>Folder not found: {folder}</h1>"
            f"<p><a href='/'>Return to main page</a></p>",
            status_code=400
        )
    
    files = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".mp4")]
    files.sort()
    if not files:
        return HTMLResponse(
            "<h1>No .mp4 files found in folder.</h1>"
            "<p><a href='/'>Return to main page</a></p>",
            status_code=400
        )
    
    with jobs_lock:
        video_files = files
        video_metadata.clear()
        processing_jobs.clear()
        progress_info.clear()
        results.clear()
        for f in files:
            try:
                meta = get_media_metadata(f)
            except Exception:
                meta = {"frame_count": 0, "frame_rate": 25.0, "width": 0, "height": 0, "channels": 0}
            video_metadata[f] = meta
            progress_info[f] = {"progress": 0, "fps": 0.0}
            job = PipelineProcessWrapper(f, live_thumbnail=True)
            processing_jobs[f] = job
            threading.Thread(target=job.start, daemon=True).start()

    html_resp = f"""
<h2>Processing started for folder:</h2>
<p>{folder}</p>
<p>
<a href="/">Return to main page</a>
</p>
"""
    return HTMLResponse(html_resp)

# -------------------
# /progress (JSON)
# -------------------
@app.get("/progress")
async def get_progress():
    global processing_jobs, progress_info, results
    with jobs_lock:
        for video, job in processing_jobs.items():
            while not job.queue.empty():
                update = job.queue.get()
                if update.get("finished", False):
                    results[video] = update.get("motion_data", [])
                    progress_info[video]["progress"] = 100
                    progress_info[video]["fps"] = update.get("fps", 0.0)
                else:
                    if update.get("progress") is not None:
                        progress_info[video]["progress"] = update["progress"]
                    if update.get("fps") is not None:
                        progress_info[video]["fps"] = update["fps"]
    # Return JSON so the main page's JS can build real progress bars
    return {"progress": progress_info}

# -------------------
# /stop_processing
# -------------------
@app.post("/stop_processing", response_class=HTMLResponse)
async def stop_processing():
    global processing_jobs
    with jobs_lock:
        for video, job in processing_jobs.items():
            job.stop()
        processing_jobs.clear()

    return HTMLResponse(
        "<h2>All processing jobs stopped.</h2>"
        "<p><a href='/'>Return to main page</a></p>"
    )

# -------------------
# /generate_xml
# -------------------
@app.post("/generate_xml", response_class=HTMLResponse)
async def generate_xml():
    global video_files, video_metadata, results
    if not video_files:
        return HTMLResponse(
            "<h1>No videos processed.</h1>"
            "<p><a href='/'>Return to main page</a></p>",
            status_code=400
        )
    
    for video in video_files:
        if video not in results:
            data = load_motion_data(video)
            results[video] = data
    
    threshold = 10
    video_files_abs = []
    metadata_list = []
    all_markers = []
    timeline_offset = 0
    for video in video_files:
        abs_video = os.path.abspath(video)
        video_files_abs.append(abs_video)
        meta = video_metadata.get(video, {"frame_count": 0})
        markers = []
        motion_data = results.get(video, {})
        if isinstance(motion_data, dict):
            for f, (dx, dy) in motion_data.items():
                if abs(dx) > threshold or abs(dy) > threshold:
                    markers.append(f)
        elif isinstance(motion_data, list):
            for tup in motion_data:
                frame, dx, dy = tup
                if abs(dx) > threshold or abs(dy) > threshold:
                    markers.append(frame)
        else:
            markers = []
        markers_offset = [m + timeline_offset for m in markers]
        all_markers.extend(markers_offset)
        timeline_offset += meta.get("frame_count", 0)
        metadata_list.append(meta)
    
    if video_files_abs:
        sample_video = video_files_abs[0]
        timeline_name = os.path.basename(os.path.dirname(sample_video))
    else:
        timeline_name = "Untitled"
    
    xmeml = create_timeline_xml(video_files_abs, metadata_list, timeline_name, markers=all_markers)
    xml_str = prettify(xmeml)
    doctype = "<!DOCTYPE xmeml>"
    final_xml = xml_str.replace('<?xml version="1.0" encoding="UTF-8"?>',
                                 '<?xml version="1.0" encoding="UTF-8"?>\n' + doctype,
                                 1)
    
    if video_files_abs:
        output_file = os.path.join(os.path.dirname(sample_video), f"{timeline_name}_markers.xml")
    else:
        output_file = os.path.join(os.getcwd(), "untitled_markers.xml")
    output_file = os.path.normpath(output_file)
    
    with open(output_file, "w", encoding="UTF-8") as f:
        f.write(final_xml)
    
    html_resp = f"""
<h2>XML Generated Successfully!</h2>
<p>File path: {output_file}</p>
<p><a href="/">Return to main page</a></p>
"""
    return HTMLResponse(html_resp)

# If you want to run this file standalone (without main.py):
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
