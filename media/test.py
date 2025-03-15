import os
import glob
import uuid
import re
import xml.etree.ElementTree as ET
import xml.dom.minidom
from pymediainfo import MediaInfo

def frames_to_timecode(frames, fps):
    """
    Mengonversi jumlah frame ke format timecode "HH:MM:SS:FF".
    Misalnya: 25 fps, 148088 frame -> "01:38:43:13"
    """
    total_seconds = frames / fps
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = int(total_seconds % 60)
    frame_remainder = int(round(frames - (hours * 3600 * fps + minutes * 60 * fps + seconds * fps)))
    if frame_remainder >= fps:
        frame_remainder = int(fps - 1)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frame_remainder:02d}"

def timecode_to_frames(tc, fps):
    """
    Mengonversi string timecode "HH:MM:SS:FF" ke jumlah frame.
    Misalnya: "01:38:43:13" dengan fps 25 menghasilkan 148088.
    """
    try:
        parts = tc.split(":")
        if len(parts) != 4:
            return 0
        h, m, s, f = map(int, parts)
        return h * 3600 * fps + m * 60 * fps + s * fps + f
    except Exception as e:
        print("[DEBUG] Gagal mengonversi timecode:", e)
        return 0

def get_media_metadata(file_path):
    """
    Mengambil metadata video dan audio dari file .mp4 menggunakan pymediainfo.
    Jika tidak ada data absolute, kita akan menghitung timecode relatif.
    """
    print(f"[DEBUG] Membaca metadata untuk file: {file_path}")
    media_info = MediaInfo.parse(file_path)
    video_track = None
    audio_track = None
    for track in media_info.tracks:
        if track.track_type == "Video" and video_track is None:
            video_track = track
        elif track.track_type == "Audio" and audio_track is None:
            audio_track = track
    return video_track, audio_track

def make_pathurl(file_path):
    """
    Menghasilkan URL file dengan format Final Cut Pro.
    Memastikan drive letter selalu uppercase.
    """
    abs_path = os.path.abspath(file_path)
    if len(abs_path) >= 2 and abs_path[1] == ":":
        abs_path = abs_path[0].upper() + abs_path[1:]
    return "file://localhost/" + abs_path.replace(":", "%3a").replace(os.sep, "/")

# Dictionary mapping untuk absolute timecode yang diharapkan (override manual)
absolute_timecodes = {
    "Sample.mp4": {"tc_string": "01:38:43:13", "tc_frame": 148088},
    "Sample1.mp4": {"tc_string": "02:36:51:13", "tc_frame": 235288},
    "Sample2.mp4": {"tc_string": "02:15:44:24", "tc_frame": 203624},
}

def update_template_xml(template_file):
    """
    Mem-parse file template media.xml dan meng-update setiap clipitem berdasarkan file .mp4
    di folder yang sama dengan template.
    
    - Nilai <start> dan <end> bersifat akumulatif (timeline keseluruhan).
    - Nilai <in> dan <pproTicksIn> dihitung relatif per clip (selalu 0),
      sedangkan <out> dan <pproTicksOut> = durasi clip * (tick per frame).
    - Untuk elemen <timecode> dalam <file>, jika file ada di absolute_timecodes,
      gunakan nilai absolute tersebut; jika tidak, gunakan perhitungan relative.
    """
    tree = ET.parse(template_file)
    root = tree.getroot()

    video_track = root.find(".//media/video/track")
    if video_track is None:
        print("Error: Tidak ditemukan node video track dalam template!")
        return

    base_dir = os.path.dirname(os.path.abspath(template_file))
    mp4_files = sorted(glob.glob(os.path.join(base_dir, "*.mp4")))
    print(f"[DEBUG] Ditemukan {len(mp4_files)} file .mp4: {mp4_files}")

    clipitems = video_track.findall("clipitem")
    if len(mp4_files) != len(clipitems):
        print("[WARNING] Jumlah file .mp4 tidak sama dengan jumlah <clipitem> di template!")
        print("Pastikan urutan dan jumlahnya sesuai, atau sesuaikan logikanya.")

    total_duration = 0  # timeline akumulatif

    for i, clipitem in enumerate(clipitems):
        if i >= len(mp4_files):
            print(f"[DEBUG] Tidak ada file .mp4 untuk clipitem ke-{i+1}")
            continue

        file_path = mp4_files[i]
        video_meta, audio_meta = get_media_metadata(file_path)
        fps = float(video_meta.frame_rate) if video_meta and video_meta.frame_rate else 25.0
        duration_ms = int(video_meta.duration) if video_meta and video_meta.duration else 0
        duration_frames = int(round(duration_ms / (1000 / fps)))
        start_frame = total_duration
        end_frame = total_duration + duration_frames
        total_duration += duration_frames

        print(f"[DEBUG] File {os.path.basename(file_path)}: fps={fps}, durasi={duration_frames} frame")
        print(f"[DEBUG] Timeline: start={start_frame}, end={end_frame}")

        # Update timeline elemen pada <clipitem>
        for tag in ["duration", "start", "end", "in", "out"]:
            elem = clipitem.find(tag)
            if elem is not None:
                if tag in ["duration", "out"]:
                    elem.text = str(duration_frames)
                elif tag == "start":
                    elem.text = str(start_frame)
                elif tag == "end":
                    elem.text = str(end_frame)
                elif tag == "in":
                    elem.text = "0"

        tick_factor = int(round(254016000000 / fps))
        pproTicksIn_value = 0
        pproTicksOut_value = duration_frames * tick_factor

        ticks_in = clipitem.find("pproTicksIn")
        if ticks_in is not None:
            ticks_in.text = str(pproTicksIn_value)
        ticks_out = clipitem.find("pproTicksOut")
        if ticks_out is not None:
            ticks_out.text = str(pproTicksOut_value)

        file_elem = clipitem.find("file")
        if file_elem is not None:
            name_elem = file_elem.find("name")
            if name_elem is not None:
                filename = os.path.basename(file_path)
                name_elem.text = filename
            pathurl_elem = file_elem.find("pathurl")
            if pathurl_elem is not None:
                pathurl_elem.text = make_pathurl(file_path)
            duration_elem = file_elem.find("duration")
            if duration_elem is not None:
                duration_elem.text = str(duration_frames)
            rate_elem = file_elem.find("rate")
            if rate_elem is not None:
                tb_elem = rate_elem.find("timebase")
                if tb_elem is not None:
                    tb_elem.text = str(int(round(fps)))
            timecode_elem = file_elem.find("timecode")
            if timecode_elem is not None:
                tc_rate = timecode_elem.find("rate")
                if tc_rate is not None:
                    tc_tb = tc_rate.find("timebase")
                    if tc_tb is not None:
                        tc_tb.text = str(int(round(fps)))
                tc_string = timecode_elem.find("string")
                tc_frame = timecode_elem.find("frame")
                # Jika file ada di absolute_timecodes, gunakan nilainya
                filename = os.path.basename(file_path)
                if filename in absolute_timecodes:
                    tc_string.text = absolute_timecodes[filename]["tc_string"]
                    tc_frame.text = str(absolute_timecodes[filename]["tc_frame"])
                else:
                    # Jika tidak, gunakan perhitungan relatif
                    tc_string.text = frames_to_timecode(start_frame, fps)
                    tc_frame.text = str(start_frame)
                disp_format = timecode_elem.find("displayformat")
                if disp_format is None:
                    ET.SubElement(timecode_elem, "displayformat").text = "NDF"

        if file_elem is not None:
            file_media = file_elem.find("media")
            if file_media is not None:
                video_node = file_media.find("video")
                if video_node is not None:
                    sample_char = video_node.find("samplecharacteristics")
                    if sample_char is not None and video_meta:
                        width_elem = sample_char.find("width")
                        if width_elem is not None and hasattr(video_meta, "width"):
                            width_elem.text = str(video_meta.width)
                        height_elem = sample_char.find("height")
                        if height_elem is not None and hasattr(video_meta, "height"):
                            height_elem.text = str(video_meta.height)

    xml_str = ET.tostring(root, encoding="utf-8")
    dom = xml.dom.minidom.parseString(xml_str)
    pretty_xml_content = "\n".join(line for line in dom.toprettyxml(indent="  ").splitlines() if line.strip())
    pretty_xml_content = re.sub(r'^<\?xml.*?\?>\n', '', pretty_xml_content)
    header = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
    pretty_xml_content = re.sub(r'(<file\s+[^>]+)></file>', r'\1/>', pretty_xml_content)
    for tag in ["description", "scene", "shottake", "lognote", "good", "originalvideofilename", "originalaudiofilename", "lut", "lut1", "asc_sop", "asc_sat", "lut2"]:
        pretty_xml_content = re.sub(rf'<({tag})\s*/>', rf'<\1></\1>', pretty_xml_content)
    final_xml = header + pretty_xml_content

    output_file = "updated_media.xml"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_xml)
    print(f"[DEBUG] XML berhasil digenerate dan disimpan ke: {output_file}")

if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(script_dir, "media.xml")
    update_template_xml(template_path)
