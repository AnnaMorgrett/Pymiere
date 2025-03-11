"""
FastAPI Web Control for Premiere Marker Generator - Real Progress Bars

- No file-upload logic (local only).
- Browsing local directories at /browse (single tab).
- Type a folder path or pick from the browser.
- Show progress bars for each .mp4 being processed (AJAX-based, no page reloads).
Logic remains unchanged.
"""

import os
import threading
import time
from typing import Optional
from fastapi import FastAPI, Form, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# Import your existing logic (unchanged)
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

# Mount static files if a 'static' folder exists.
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# ------------------- Root UI Page -------------------
@app.get("/", response_class=HTMLResponse)
async def root():
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Premiere Marker Generator - Web Control</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    /* Reset & base styles */
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', Tahoma, sans-serif;
      background: linear-gradient(135deg, #1e1e2f, #121221);
      color: #e0e0e0;
      min-height: 100vh;
      padding: 20px;
    }
    .container {
      max-width: 900px;
      margin: 0 auto;
      background: #2a2a3d;
      padding: 30px;
      border-radius: 10px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.4);
    }
    h1, h2, h3 {
      margin-bottom: 20px;
      color: #60afff;
      text-align: center;
    }
    p {
      margin-bottom: 20px;
      text-align: center;
    }
    .flex-row {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      align-items: center;
      gap: 10px;
      margin-bottom: 20px;
    }
    input[type="text"] {
      width: 400px;
      padding: 12px;
      border: 1px solid #444;
      border-radius: 5px;
      background: #1e1e1e;
      color: #e0e0e0;
      font-size: 1rem;
    }
    button {
      padding: 12px 24px;
      background: #444;
      border: none;
      border-radius: 5px;
      color: #e0e0e0;
      font-size: 1rem;
      cursor: pointer;
      transition: background 0.3s, transform 0.2s;
    }
    button:hover {
      background: #555;
      transform: scale(1.02);
    }
    a {
      color: #60afff;
      text-decoration: none;
      font-size: 1rem;
    }
    a:hover { text-decoration: underline; }
    .progress-container {
      background: #1e1e1e;
      padding: 20px;
      border-radius: 8px;
      min-height: 120px;
    }
    .progressRow {
      margin-bottom: 15px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }
    .progressRow span {
      font-size: 0.95rem;
      margin-right: 6px;
    }
    progress {
      width: 220px;
      height: 20px;
      appearance: none;
    }
    progress::-webkit-progress-bar {
      background: #333;
      border-radius: 10px;
    }
    progress::-webkit-progress-value {
      background: #60afff;
      border-radius: 10px;
    }
    @media (max-width: 600px) {
      input[type="text"] { width: 100%; }
      progress { width: 100%; }
    }
  </style>
</head>
<body>
<div class="container">
  <h1>Premiere Marker Generator - Web Control</h1>
  <p><strong>Browse local directories on the server:</strong>
     <a href="/browse">Open Folder Browser</a>
  </p>
  <h2>Type Folder Path (Server-based)</h2>
  <div class="flex-row">
    <input type="text" id="folderInput" placeholder="C:/Users/Karma/Pymiere/media" />
    <button onclick="selectFolder()">Start Processing</button>
  </div>
  <div class="flex-row">
    <button onclick="stopProcessing()">Stop Processing</button>
    <button onclick="generateXML()">Generate XML</button>
  </div>
  <h3>Processing Progress</h3>
  <div class="progress-container" id="progressBox">
    <!-- Dynamic progress bars will appear here -->
  </div>
</div>
<script>
async function selectFolder() {
  const folderValue = document.getElementById("folderInput").value.trim();
  if (!folderValue) {
    alert("Please enter a folder path first!");
    return;
  }
  const formData = new FormData();
  formData.append("folder", folderValue);
  try {
    const resp = await fetch("/select_folder", { method: "POST", body: formData });
    const data = await resp.json();
    if (data.error) {
      alert("Error: " + data.error);
    } else {
      console.log("Processing started for folder:", folderValue);
      // No need to redirect; the page stays and pollProgress() updates the progress.
    }
  } catch(e) {
    alert("Failed to start processing. Check console for details.");
    console.error(e);
  }
}

async function stopProcessing() {
  try {
    const resp = await fetch('/stop_processing', { method: 'POST' });
    const data = await resp.json();
    if (data.error) {
      alert("Error: " + data.error);
    } else {
      alert("Processing stopped.");
    }
  } catch(e) {
    alert("Failed to stop processing. Check console for details.");
    console.error(e);
  }
}

async function generateXML() {
  try {
    const resp = await fetch('/generate_xml', { method: 'POST' });
    const data = await resp.json();
    if (data.error) {
      alert("Error: " + data.error);
    } else {
      alert("XML generated at: " + data.file_path);
    }
  } catch(e) {
    alert("Failed to generate XML. Check console for details.");
    console.error(e);
  }
}

async function pollProgress() {
  try {
    const resp = await fetch('/progress');
    const data = await resp.json();
    const progressBox = document.getElementById('progressBox');
    if (!progressBox) return;
    progressBox.innerHTML = '';
    const progressData = data.progress;
    const videoPaths = Object.keys(progressData);
    if (videoPaths.length === 0) {
      progressBox.innerHTML = '<p>No active videos in progress.</p>';
      return;
    }
    for (const vp of videoPaths) {
      const info = progressData[vp];
      const row = document.createElement('div');
      row.classList.add('progressRow');
      const nameSpan = document.createElement('span');
      nameSpan.textContent = vp;
      row.appendChild(nameSpan);
      const progEl = document.createElement('progress');
      progEl.max = 100;
      progEl.value = info.progress;
      row.appendChild(progEl);
      const fpsSpan = document.createElement('span');
      fpsSpan.textContent = `${info.progress}% - ${info.fps.toFixed(2)} fps`;
      row.appendChild(fpsSpan);
      progressBox.appendChild(row);
    }
  } catch(e) {
    console.error("Error polling progress:", e);
  }
}
setInterval(pollProgress, 1000);
</script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


# ------------------- Directory Browser -------------------
@app.get("/browse", response_class=HTMLResponse)
async def browse(path: Optional[str] = Query(default=None)):
    if path is None or path.strip() == "":
        path = os.path.abspath(os.path.join(os.getcwd(), ".."))
    path = os.path.abspath(path)
    if not os.path.isdir(path):
        return HTMLResponse(
            f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Browse - Invalid</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{
      font-family: 'Segoe UI', sans-serif;
      background: linear-gradient(135deg, #1e1e2f, #121221);
      color: #e0e0e0;
      padding: 20px;
      text-align: center;
    }}
    .container {{
      max-width: 600px;
      margin: 0 auto;
      background: #2a2a3d;
      padding: 30px;
      border-radius: 10px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.4);
    }}
    a {{
      color: #60afff;
      text-decoration: none;
      font-size: 1rem;
    }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Invalid directory: {path}</h1>
    <p><a href="/">Return to main page</a></p>
  </div>
</body>
</html>
""",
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
            f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Browse - Permission Denied</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{
      font-family: 'Segoe UI', sans-serif;
      background: linear-gradient(135deg, #1e1e2f, #121221);
      color: #e0e0e0;
      padding: 20px;
      text-align: center;
    }}
    .container {{
      max-width: 600px;
      margin: 0 auto;
      background: #2a2a3d;
      padding: 30px;
      border-radius: 10px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.4);
    }}
    a {{
      color: #60afff;
      text-decoration: none;
      font-size: 1rem;
    }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Permission denied: {path}</h1>
    <p><a href="/">Return to main page</a></p>
  </div>
</body>
</html>
""",
            status_code=403
        )

    entries.sort(key=lambda x: (not x[1], x[0].lower()))
    parent_dir = os.path.abspath(os.path.join(path, ".."))
    parent_link = f"/browse?path={parent_dir}"

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Browse - {path}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    * {{
      box-sizing: border-box; margin: 0; padding: 0;
    }}
    body {{
      font-family: 'Segoe UI', sans-serif;
      background: linear-gradient(135deg, #1e1e2f, #121221);
      color: #e0e0e0;
      min-height: 100vh;
      padding: 20px;
    }}
    .container {{
      max-width: 900px;
      margin: 0 auto;
      background: #2a2a3d;
      padding: 30px;
      border-radius: 10px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.4);
    }}
    h1 {{
      margin-bottom: 20px;
      text-align: center;
      color: #60afff;
    }}
    p {{
      margin-bottom: 20px;
      text-align: center;
    }}
    a {{
      color: #60afff;
      text-decoration: none;
      font-size: 1rem;
    }}
    a:hover {{
      text-decoration: underline;
    }}
    button {{
      padding: 10px 20px;
      background: #444;
      border: none;
      border-radius: 5px;
      color: #e0e0e0;
      font-size: 1rem;
      cursor: pointer;
      transition: background 0.3s, transform 0.2s;
    }}
    button:hover {{
      background: #555;
      transform: scale(1.02);
    }}
    hr {{ margin: 20px 0; border: none; border-top: 1px solid #444; }}
    .item-list {{
      list-style: none;
      margin-top: 20px;
    }}
    .item-list li {{
      margin-bottom: 8px;
      font-size: 1rem;
    }}
    .item-list li a {{
      color: #8bc6ff;
    }}
    .btn-row {{
      display: flex;
      justify-content: center;
      margin-bottom: 20px;
    }}
    .btn-row form {{
      display: inline-block;
      margin: 0 10px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Server-Side Directory Browser</h1>
    <p>Current directory: <strong>{path}</strong></p>
    <p>
      <a href="{parent_link}">Go up one level</a> | 
      <a href="/">Return to main page</a>
    </p>
    <div class="btn-row">
      <form action="/select_folder" method="post">
        <input type="hidden" name="folder" value="{path}" />
        <button type="submit">Select This Folder</button>
      </form>
    </div>
    <hr/>
    <h3>Subdirectories / .mp4 files:</h3>
    <ul class="item-list">
"""
    for name, is_dir in entries:
        full_path = os.path.join(path, name)
        if is_dir:
            link = f"/browse?path={full_path}"
            html += f'<li>[DIR] <a href="{link}" class="dir">{name}</a></li>'
        else:
            html += f'<li>{name}</li>'
    html += """
    </ul>
  </div>
  <script>
    async function selectThisFolder() {
      try {
        const formData = new FormData();
        formData.append("folder", "{path}");
        const resp = await fetch("/select_folder", {
          method: "POST",
          body: formData
        });
        const data = await resp.json();
        if (data.error) {
          alert("Error: " + data.error);
        } else {
          alert("Processing started for folder: {path}");
          window.location.href = "/";
        }
      } catch(e) {
        alert("Failed to select folder. Check console.");
        console.error(e);
      }
    }
  </script>
  <div class="btn-row">
    <button onclick="selectThisFolder()">Select This Folder</button>
  </div>
</body>
</html>
"""
    return HTMLResponse(html)


# ------------------- /select_folder (AJAX, JSON response) -------------------
@app.post("/select_folder")
async def select_folder(folder: str = Form(...)):
    # Automatically convert backslashes to forward slashes.
    folder = folder.replace("\\", "/")
    folder = os.path.normpath(folder)
    if not os.path.isdir(folder):
        return JSONResponse({"error": f"Folder not found: {folder}"}, status_code=400)
    
    with jobs_lock:
        video_files.clear()
        video_metadata.clear()
        processing_jobs.clear()
        progress_info.clear()
        results.clear()
        for f in os.listdir(folder):
            if f.lower().endswith(".mp4"):
                full_path = os.path.join(folder, f)
                video_files.append(full_path)
        video_files.sort()
        if not video_files:
            return JSONResponse({"error": "No .mp4 files found in folder."}, status_code=400)
        for f in video_files:
            try:
                meta = get_media_metadata(f)
            except Exception:
                meta = {"frame_count": 0, "frame_rate": 25.0, "width": 0, "height": 0, "channels": 0}
            video_metadata[f] = meta
            progress_info[f] = {"progress": 0, "fps": 0.0}
            job = PipelineProcessWrapper(f, live_thumbnail=True)
            processing_jobs[f] = job
            threading.Thread(target=job.start, daemon=True).start()
    
    return {"success": True}


# ------------------- /progress (JSON) -------------------
@app.get("/progress")
async def get_progress():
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
    return {"progress": progress_info}


# ------------------- /stop_processing (JSON) -------------------
@app.post("/stop_processing")
async def stop_processing():
    with jobs_lock:
        for video, job in processing_jobs.items():
            job.stop()
        processing_jobs.clear()
    return {"success": True}


# ------------------- /generate_xml (JSON) -------------------
@app.post("/generate_xml")
async def generate_xml():
    if not video_files:
        return JSONResponse({"error": "No videos processed."}, status_code=400)
    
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
    
    return {"success": True, "file_path": output_file}


# ------------------- Run with Uvicorn if standalone -------------------
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
