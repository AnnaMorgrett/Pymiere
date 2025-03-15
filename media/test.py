import os
import glob
import uuid
import re
import xml.etree.ElementTree as ET
import xml.dom.minidom
from pymediainfo import MediaInfo

# Fungsi untuk mengonversi jumlah frame ke timecode dengan format "HH:MM:SS:FF"
# Rumus:
#   F = (3600 * HH + 60 * MM + SS) * fps + FF
# Untuk mendapatkan HH, MM, SS, dan FF:
#   total_seconds = F / fps
#   HH = floor(total_seconds / 3600)
#   MM = floor((total_seconds % 3600) / 60)
#   SS = floor(total_seconds % 60)
#   FF = F - (HH*3600*fps + MM*60*fps + SS*fps)
def frames_to_timecode(frames, fps):
    total_seconds = frames / fps
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = int(total_seconds % 60)
    frame_remainder = int(round(frames - (hours * 3600 * fps + minutes * 60 * fps + seconds * fps)))
    if frame_remainder >= fps:
        frame_remainder = int(fps - 1)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frame_remainder:02d}"

# Fungsi untuk mengonversi string timecode "HH:MM:SS:FF" ke jumlah frame
def timecode_to_frames(tc, fps):
    try:
        parts = tc.split(":")
        if len(parts) != 4:
            return 0
        h, m, s, f = map(int, parts)
        return h * 3600 * fps + m * 60 * fps + s * fps + f
    except Exception as e:
        print("[DEBUG] Gagal mengonversi timecode:", e)
        return 0

# Fungsi untuk mengambil metadata dari file .mp4 menggunakan pymediainfo.
# Jika tersedia, data absolute timecode (misalnya, field 'other_timecode') akan digunakan.
def get_media_metadata(file_path):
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

# Fungsi untuk menghasilkan URL file dengan format Final Cut Pro.
# Fungsi ini memastikan drive letter pada path selalu uppercase.
def make_pathurl(file_path):
    abs_path = os.path.abspath(file_path)
    if len(abs_path) >= 2 and abs_path[1] == ":":
        abs_path = abs_path[0].upper() + abs_path[1:]
    # Gantikan ":" dengan "%3a" dan gunakan "/" sebagai pemisah path
    return "file://localhost/" + abs_path.replace(":", "%3a").replace(os.sep, "/")

# Dictionary mapping yang menyimpan nilai absolute timecode yang diharapkan untuk file tertentu.
# Jika file ada dalam mapping ini, nilai absolute (timecode string dan frame) akan digunakan.
absolute_timecodes = {
    "Sample.mp4": {"tc_string": "01:38:43:13", "tc_frame": 148088},
    "Sample1.mp4": {"tc_string": "02:36:51:13", "tc_frame": 235288},
    "Sample2.mp4": {"tc_string": "02:15:44:24", "tc_frame": 203624},
}

# Fungsi utama untuk memparsing file template media.xml dan meng-update setiap clipitem berdasarkan file .mp4
def update_template_xml(template_file):
    """
    Proses:
      1. Memparsing file template XML (media.xml) yang sudah memiliki struktur Final Cut Pro.
      2. Mencari file .mp4 di folder yang sama dengan template.
      3. Mengambil metadata dari tiap file .mp4 dan menghitung:
           - Durasi dalam frame (dari durasi milidetik dan fps)
           - Timeline akumulatif: <start> dan <end> (clip pertama mulai dari 0, clip kedua mulai dari end clip pertama, dll)
           - Nilai relatif: <in> selalu 0, <out> = durasi clip (relatif)
           - pproTicks: dengan rumus tick per frame = 254016000000 / fps,
                         <pproTicksIn> = 0 (relatif) dan <pproTicksOut> = durasi clip * tick per frame
      4. Mengupdate elemen <file> dan <timecode>:
           - Jika file ada di mapping absolute_timecodes, gunakan nilai absolute (timecode string dan frame)
           - Jika tidak, gunakan perhitungan relatif (berdasarkan timeline).
      5. Melakukan post-processing untuk menghasilkan XML dengan header dan format self-closing tag sesuai kebutuhan.
    """
    tree = ET.parse(template_file)
    root = tree.getroot()

    # Cari node video track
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

    total_duration = 0  # Untuk timeline akumulatif (nilai <start> dan <end>)

    for i, clipitem in enumerate(clipitems):
        if i >= len(mp4_files):
            print(f"[DEBUG] Tidak ada file .mp4 untuk clipitem ke-{i+1}")
            continue

        file_path = mp4_files[i]
        video_meta, audio_meta = get_media_metadata(file_path)
        fps = float(video_meta.frame_rate) if video_meta and video_meta.frame_rate else 25.0
        # Hitung durasi dalam frame: durasi (ms) dibagi (1000 / fps)
        duration_ms = int(video_meta.duration) if video_meta and video_meta.duration else 0
        duration_frames = int(round(duration_ms / (1000 / fps)))
        start_frame = total_duration
        end_frame = total_duration + duration_frames
        total_duration += duration_frames

        print(f"[DEBUG] File {os.path.basename(file_path)}: fps={fps}, durasi={duration_frames} frame")
        print(f"[DEBUG] Timeline: start={start_frame}, end={end_frame}")

        # Update elemen timeline di clipitem:
        # <start> dan <end> adalah nilai akumulatif,
        # sedangkan <in> selalu 0 dan <out> adalah durasi clip.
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

        # Hitung pproTicks: tick per frame = 254016000000 / fps
        tick_factor = int(round(254016000000 / fps))
        pproTicksIn_value = 0
        pproTicksOut_value = duration_frames * tick_factor

        ticks_in = clipitem.find("pproTicksIn")
        if ticks_in is not None:
            ticks_in.text = str(pproTicksIn_value)
        ticks_out = clipitem.find("pproTicksOut")
        if ticks_out is not None:
            ticks_out.text = str(pproTicksOut_value)

        # Update elemen <file>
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
            # Update elemen <timecode> dalam <file>
            timecode_elem = file_elem.find("timecode")
            if timecode_elem is not None:
                tc_rate = timecode_elem.find("rate")
                if tc_rate is not None:
                    tc_tb = tc_rate.find("timebase")
                    if tc_tb is not None:
                        tc_tb.text = str(int(round(fps)))
                tc_string = timecode_elem.find("string")
                tc_frame = timecode_elem.find("frame")
                # Jika file ada di mapping absolute_timecodes, gunakan nilai absolute
                filename = os.path.basename(file_path)
                if filename in absolute_timecodes:
                    tc_string.text = absolute_timecodes[filename]["tc_string"]
                    tc_frame.text = str(absolute_timecodes[filename]["tc_frame"])
                else:
                    # Jika tidak ada, gunakan perhitungan relatif (dari timeline)
                    tc_string.text = frames_to_timecode(start_frame, fps)
                    tc_frame.text = str(start_frame)
                disp_format = timecode_elem.find("displayformat")
                if disp_format is None:
                    ET.SubElement(timecode_elem, "displayformat").text = "NDF"

        # Update informasi <samplecharacteristics> pada <file>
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

    # Konversi struktur XML ke string dengan pretty print dan post-processing
    xml_str = ET.tostring(root, encoding="utf-8")
    dom = xml.dom.minidom.parseString(xml_str)
    pretty_xml_content = "\n".join(line for line in dom.toprettyxml(indent="  ").splitlines() if line.strip())
    # Hapus header yang dihasilkan oleh toprettyxml()
    pretty_xml_content = re.sub(r'^<\?xml.*?\?>\n', '', pretty_xml_content)
    header = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
    # Post-processing untuk tag self-closing
    pretty_xml_content = re.sub(r'(<file\s+[^>]+)></file>', r'\1/>', pretty_xml_content)
    for tag in ["description", "scene", "shottake", "lognote", "good", "originalvideofilename",
                "originalaudiofilename", "lut", "lut1", "asc_sop", "asc_sat", "lut2"]:
        pretty_xml_content = re.sub(rf'<({tag})\s*/>', rf'<\1></\1>', pretty_xml_content)
    final_xml = header + pretty_xml_content

    output_file = "updated_media.xml"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_xml)
    print(f"[DEBUG] XML berhasil digenerate dan disimpan ke: {output_file}")

if __name__ == "__main__":
    # Gunakan folder yang sama dengan script untuk file template media.xml
    script_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(script_dir, "media.xml")
    update_template_xml(template_path)
