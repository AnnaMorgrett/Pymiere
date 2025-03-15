import os
import glob
import uuid
import re
import xml.etree.ElementTree as ET
import xml.dom.minidom
from pymediainfo import MediaInfo
from pprint import pprint

def frames_to_timecode(frames, fps):
    """
    Mengonversi jumlah frame ke format timecode "HH:MM:SS:FF".
    Contoh: 25 fps, 148088 frame -> "01:38:43:13"
    """
    total_seconds = frames / fps
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = int(total_seconds % 60)
    frame_remainder = int(round(frames - (hours * 3600 * fps + minutes * 60 * fps + seconds * fps)))
    if frame_remainder >= fps:
        frame_remainder = int(fps - 1)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frame_remainder:02d}"

def get_media_metadata(file_path):
    """
    Mengambil metadata video dan audio dari file .mp4 menggunakan pymediainfo.
    Jika tersedia, atribut timecode_string dan timecode_frame diharapkan ada.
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
    if video_track is None:
        print(f"[DEBUG] Tidak ada track video pada: {file_path}")
    if audio_track is None:
        print(f"[DEBUG] Tidak ada track audio pada: {file_path}")
    return video_track, audio_track

def make_pathurl(file_path):
    """
    Membuat path URL dengan format Final Cut Pro (file://localhost/...)
    """
    abs_path = os.path.abspath(file_path)
    return "file://localhost/" + abs_path.replace(":", "%3a").replace(os.sep, "/")

def update_template_xml(template_file):
    """
    Mem-parse file template media.xml dan meng-update setiap clipitem berdasarkan metadata file .mp4.
    - Nilai <start> dan <end> bersifat akumulatif (timeline keseluruhan).
    - Namun, nilai <in> dan <out> (serta <pproTicksIn> dan <pproTicksOut>) dihitung secara relatif per clip:
      <in> selalu 0 dan <out> = durasi_clip.
    - pproTicksIn = 0, pproTicksOut = durasi_clip * (254016000000 / fps).
    - Timecode (<string> dan <frame>) menggunakan metadata jika tersedia, atau default relatif (dari 0).
    """
    # Parse file template media.xml
    tree = ET.parse(template_file)
    root = tree.getroot()

    # Cari node video track: <sequence>/<media>/<video>/<track>
    video_track = root.find(".//media/video/track")
    if video_track is None:
        print("Error: Tidak ditemukan node video track dalam template!")
        return

    # Dapatkan daftar file .mp4 di folder yang sama dengan template
    base_dir = os.path.dirname(os.path.abspath(template_file))
    mp4_files = sorted(glob.glob(os.path.join(base_dir, "*.mp4")))
    print(f"[DEBUG] Ditemukan {len(mp4_files)} file .mp4: {mp4_files}")

    # Jika jumlah file .mp4 tidak sama dengan jumlah <clipitem> di template, beri peringatan
    clipitems = video_track.findall("clipitem")
    if len(mp4_files) != len(clipitems):
        print("[WARNING] Jumlah file .mp4 tidak sama dengan jumlah <clipitem> di template!")
        print("Pastikan urutan dan jumlahnya sesuai, atau sesuaikan logikanya.")

    total_duration = 0  # untuk nilai akumulatif <start> dan <end> di timeline

    # Proses setiap clipitem
    for i, clipitem in enumerate(clipitems):
        if i >= len(mp4_files):
            print(f"[DEBUG] Tidak ada file .mp4 untuk clipitem ke-{i+1}")
            continue

        file_path = mp4_files[i]
        video_meta, audio_meta = get_media_metadata(file_path)
        fps = float(video_meta.frame_rate) if video_meta and video_meta.frame_rate else 25.0
        duration_ms = int(video_meta.duration) if video_meta and video_meta.duration else 0
        duration_frames = int(round(duration_ms / (1000 / fps)))
        # Akumulasi timeline: clip pertama dimulai dari 0, clip kedua mulai dari end clip pertama, dst.
        start_frame = total_duration
        end_frame = total_duration + duration_frames
        total_duration += duration_frames

        print(f"[DEBUG] File {os.path.basename(file_path)}: fps={fps}, duration_ms={duration_ms}, frames={duration_frames}")
        print(f"[DEBUG] Timeline: start={start_frame}, end={end_frame}")

        # Update elemen dasar pada <clipitem>
        # Nilai <start> dan <end> di-set kumulatif, tetapi <in> dan <out> di-set relatif (0 dan durasi_clip)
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

        # Hitung tick_factor untuk clip ini (ticks per frame) berdasarkan 254016000000 tick/s
        tick_factor = int(round(254016000000 / fps))
        pproTicksIn_value = 0  # selalu 0 untuk masing-masing clip
        pproTicksOut_value = duration_frames * tick_factor

        ticks_in = clipitem.find("pproTicksIn")
        if ticks_in is not None:
            ticks_in.text = str(pproTicksIn_value)
        ticks_out = clipitem.find("pproTicksOut")
        if ticks_out is not None:
            ticks_out.text = str(pproTicksOut_value)

        # Update elemen <file> dalam clipitem
        file_elem = clipitem.find("file")
        if file_elem is not None:
            name_elem = file_elem.find("name")
            if name_elem is not None:
                name_elem.text = os.path.basename(file_path)
            pathurl_elem = file_elem.find("pathurl")
            if pathurl_elem is not None:
                pathurl_elem.text = make_pathurl(file_path)
            duration_elem = file_elem.find("duration")
            if duration_elem is not None:
                duration_elem.text = str(duration_frames)
            # Update elemen <rate> dalam <file>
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
                # Coba gunakan metadata timecode (misalnya, jika video_meta.to_data() memiliki info)
                data = video_meta.to_data() if video_meta else {}
                if 'timecode' in data and data['timecode'] != "00:00:00:00":
                    tc_string.text = data['timecode']
                else:
                    # Jika tidak ada, gunakan nilai yang sesuai dari template (seharusnya sudah ada di template)
                    # Namun, jika masih default ("00:00:00:00"), kita biarkan
                    pass
                if 'timecode_frame' in data and int(data['timecode_frame']) > 0:
                    tc_frame.text = str(data['timecode_frame'])
                else:
                    # Jika tidak ada, biarkan nilai yang sudah ada
                    pass

        # Update informasi video pada <samplecharacteristics>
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
                        # Elemen lain tetap dari template

    # Tulis ulang XML dengan pretty print tanpa baris kosong berlebih
    xml_str = ET.tostring(root, encoding="utf-8")
    dom = xml.dom.minidom.parseString(xml_str)
    pretty_xml_content = "\n".join(line for line in dom.toprettyxml(indent="  ").splitlines() if line.strip())
    
    # Hapus header dari hasil toprettyxml() jika ada
    pretty_xml_content = re.sub(r'^<\?xml.*?\?>\n', '', pretty_xml_content)
    
    # Tambahkan deklarasi XML dan DOCTYPE di awal
    header = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
    
    # Post-processing:
    # 1. Untuk tag <file> yang kosong, pastikan self-closing: <file .../>
    pretty_xml_content = re.sub(r'(<file\s+[^>]+)></file>', r'\1/>', pretty_xml_content)
    # 2. Untuk tag-tag tertentu, seperti <description>, <scene>, <shottake>, <lognote>, <good>,
    #    <originalvideofilename>, <originalaudiofilename>, ubah self-closing menjadi eksplisit:
    pretty_xml_content = re.sub(r'<(description|scene|shottake|lognote|good|originalvideofilename|originalaudiofilename)\s*/>',
                                r'<\1></\1>', pretty_xml_content)
    # 3. Untuk tag-tag <lut>, <lut1>, <asc_sop>, <asc_sat>, dan <lut2>, ubah self-closing menjadi eksplisit.
    pretty_xml_content = re.sub(r'<(lut|lut1|asc_sop|asc_sat|lut2)\s*/>',
                                r'<\1></\1>', pretty_xml_content)
    
    final_xml = header + pretty_xml_content
    
    output_file = "updated_media.xml"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_xml)
    print(f"[DEBUG] XML berhasil digenerate dan disimpan ke: {output_file}")

if __name__ == "__main__":
    template_path = "C:/Users/Karma/pymiere/media/media.xml"
    update_template_xml(template_path)
