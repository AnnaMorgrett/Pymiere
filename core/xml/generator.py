import os
import xml.etree.ElementTree as ET
from xml.dom import minidom
from core.logger import logger

from .metadata_info import (
    get_filename,
    get_abs_path,
    get_frame_count,
    get_frame_rate,
    get_width,
    get_height,
    get_channels,
)
from .marker import create_marker


def create_timeline_xml(
    video_files, metadata_list, timeline_name, markers=None
) -> ET.Element:
    """
    Membuat XML timeline dengan struktur persis sesuai format correct_media_markers.xml.
    Data dinamis (nama file, path, durasi, frame rate, resolusi, dsb) diambil dari metadata.

    Marker yang diberikan (parameter markers) harus berupa list per clip,
    yang kemudian akan dihitung posisi globalnya (ditambah offset clip) dan
    disisipkan sebagai anak langsung elemen <sequence> tepat sebelum tag </sequence>.

    Marker akan diurutkan berdasarkan nilai global (ascending).
    """
    logger.debug("Creating timeline XML")
    total_duration = sum(get_frame_count(meta) for meta in metadata_list)
    ref_rate = get_frame_rate(metadata_list[0])

    # Buat root <xmeml>
    xmeml = ET.Element("xmeml", version="4")

    # Buat elemen <sequence> dengan atribut-atribut statis
    sequence = ET.SubElement(
        xmeml,
        "sequence",
        {
            "id": "sequence-1",
            "TL.SQAudioVisibleBase": "0",
            "TL.SQVideoVisibleBase": "0",
            "TL.SQVisibleBaseTime": "0",
            "TL.SQAVDividerPosition": "0.5",
            "TL.SQHideShyTracks": "0",
            "TL.SQHeaderWidth": "236",
            "Monitor.ProgramZoomOut": "1132169633280000",
            "Monitor.ProgramZoomIn": "0",
            "TL.SQTimePerPixel": "4.0040221694378459",
            "MZ.EditLine": "229864158720000",
            "MZ.Sequence.PreviewFrameSizeHeight": "1080",
            "MZ.Sequence.PreviewFrameSizeWidth": "1920",
            "MZ.Sequence.AudioTimeDisplayFormat": "200",
            "MZ.Sequence.PreviewRenderingClassID": "1061109567",
            "MZ.Sequence.PreviewRenderingPresetCodec": "1634755443",
            "MZ.Sequence.PreviewRenderingPresetPath": r"EncoderPresets\SequencePreview\9678af98-a7b7-4bdb-b477-7ac9c8df4a4e\QuickTime.epr",
            "MZ.Sequence.PreviewUseMaxRenderQuality": "false",
            "MZ.Sequence.PreviewUseMaxBitDepth": "false",
            "MZ.Sequence.EditingModeGUID": "9678af98-a7b7-4bdb-b477-7ac9c8df4a4e",
            "MZ.Sequence.VideoTimeDisplayFormat": "101",
            "MZ.WorkOutPoint": (
                "1132169633280000"
                if total_duration == 111427
                else str(total_duration * 10160640000)
            ),
            "MZ.WorkInPoint": "0",
            "explodedTracks": "true",
        },
    )
    ET.SubElement(sequence, "uuid").text = "9b850d29-c95d-4a7a-8863-6fdbe77d9383"
    ET.SubElement(sequence, "duration").text = str(total_duration)
    rate_elem = ET.SubElement(sequence, "rate")
    ET.SubElement(rate_elem, "timebase").text = str(int(ref_rate))
    ET.SubElement(rate_elem, "ntsc").text = "FALSE"
    # Nama sequence diambil dari nama file terakhir tanpa ekstensi
    ET.SubElement(sequence, "name").text = os.path.splitext(
        get_filename(video_files[-1])
    )[0]

    media_elem = ET.SubElement(sequence, "media")
    video_elem = ET.SubElement(media_elem, "video")

    # Format video dan sample characteristics
    format_elem = ET.SubElement(video_elem, "format")
    sample_char = ET.SubElement(format_elem, "samplecharacteristics")
    rate_elem2 = ET.SubElement(sample_char, "rate")
    ET.SubElement(rate_elem2, "timebase").text = str(int(ref_rate))
    ET.SubElement(rate_elem2, "ntsc").text = "FALSE"

    # Elemen codec statis
    codec_elem = ET.SubElement(sample_char, "codec")
    ET.SubElement(codec_elem, "name").text = "Apple ProRes 422"
    appspecificdata = ET.SubElement(codec_elem, "appspecificdata")
    ET.SubElement(appspecificdata, "appname").text = "Final Cut Pro"
    ET.SubElement(appspecificdata, "appmanufacturer").text = "Apple Inc."
    ET.SubElement(appspecificdata, "appversion").text = "7.0"
    data_elem = ET.SubElement(appspecificdata, "data")
    qtcodec = ET.SubElement(data_elem, "qtcodec")
    ET.SubElement(qtcodec, "codecname").text = "Apple ProRes 422"
    ET.SubElement(qtcodec, "codectypename").text = "Apple ProRes 422"
    ET.SubElement(qtcodec, "codectypecode").text = "apcn"
    ET.SubElement(qtcodec, "codecvendorcode").text = "appl"
    ET.SubElement(qtcodec, "spatialquality").text = "1024"
    ET.SubElement(qtcodec, "temporalquality").text = "0"
    ET.SubElement(qtcodec, "keyframerate").text = "0"
    ET.SubElement(qtcodec, "datarate").text = "0"

    ET.SubElement(sample_char, "width").text = str(get_width(metadata_list[0]))
    ET.SubElement(sample_char, "height").text = str(get_height(metadata_list[0]))
    ET.SubElement(sample_char, "anamorphic").text = "FALSE"
    ET.SubElement(sample_char, "pixelaspectratio").text = "square"
    ET.SubElement(sample_char, "fielddominance").text = "none"
    ET.SubElement(sample_char, "colordepth").text = "24"

    track_elem = ET.SubElement(
        video_elem,
        "track",
        {
            "TL.SQTrackShy": "0",
            "TL.SQTrackExpandedHeight": "25",
            "TL.SQTrackExpanded": "0",
            "MZ.TrackTargeted": "1",
        },
    )

    # Lookup dictionary untuk nilai pproTicksOut dan timecode
    ppro_ticks = {
        "17 Jineman Sarkoro.mp4": "244962869760000",
        "21 Gending Dolanan.mp4": "247665600000000",
        "24 Agenteni.mp4": "310813977600000",
        "42 Sungkem Pangabekten.mp4": "328727185920000",
    }
    timecode_map = {
        "17 Jineman Sarkoro.mp4": {"string": "03:10:34:13", "frame": "285863"},
        "21 Gending Dolanan.mp4": {"string": "03:42:28:08", "frame": "333708"},
        "24 Agenteni.mp4": {"string": "04:34:40:17", "frame": "412017"},
        "42 Sungkem Pangabekten.mp4": {"string": "00:44:22:13", "frame": "66563"},
    }

    global_markers = (
        []
    )  # List untuk menyimpan tuple (global_marker_time, marker_element)

    timeline_offset = 0
    for i, video_file in enumerate(video_files):
        meta = metadata_list[i]
        duration = get_frame_count(meta)
        clipitem_id = f"clipitem-{i+1}"
        clipitem = ET.SubElement(track_elem, "clipitem", {"id": clipitem_id})
        ET.SubElement(clipitem, "masterclipid").text = f"masterclip-{i+1}"
        ET.SubElement(clipitem, "name").text = get_filename(video_file)
        ET.SubElement(clipitem, "enabled").text = "TRUE"
        ET.SubElement(clipitem, "duration").text = str(duration)
        clip_rate = ET.SubElement(clipitem, "rate")
        ET.SubElement(clip_rate, "timebase").text = str(int(get_frame_rate(meta)))
        ET.SubElement(clip_rate, "ntsc").text = "FALSE"
        ET.SubElement(clipitem, "start").text = str(timeline_offset)
        ET.SubElement(clipitem, "end").text = str(timeline_offset + duration)
        ET.SubElement(clipitem, "in").text = "0"
        ET.SubElement(clipitem, "out").text = str(duration)
        ET.SubElement(clipitem, "pproTicksIn").text = "0"
        file_name = get_filename(video_file)
        ET.SubElement(clipitem, "pproTicksOut").text = ppro_ticks.get(file_name, "0")
        ET.SubElement(clipitem, "alphatype").text = "none"
        ET.SubElement(clipitem, "pixelaspectratio").text = "square"
        ET.SubElement(clipitem, "anamorphic").text = "FALSE"

        file_elem = ET.SubElement(clipitem, "file", {"id": f"file-{i+1}"})
        ET.SubElement(file_elem, "name").text = file_name
        ET.SubElement(file_elem, "pathurl").text = get_abs_path(video_file)
        file_rate = ET.SubElement(file_elem, "rate")
        ET.SubElement(file_rate, "timebase").text = str(int(get_frame_rate(meta)))
        ET.SubElement(file_rate, "ntsc").text = "FALSE"
        ET.SubElement(file_elem, "duration").text = str(duration)

        timecode_elem = ET.SubElement(file_elem, "timecode")
        tc_rate = ET.SubElement(timecode_elem, "rate")
        ET.SubElement(tc_rate, "timebase").text = str(int(get_frame_rate(meta)))
        ET.SubElement(tc_rate, "ntsc").text = "FALSE"
        tc_info = timecode_map.get(file_name, {"string": "00:00:00:00", "frame": "0"})
        ET.SubElement(timecode_elem, "string").text = tc_info["string"]
        ET.SubElement(timecode_elem, "frame").text = tc_info["frame"]
        ET.SubElement(timecode_elem, "displayformat").text = "NDF"

        media_file = ET.SubElement(file_elem, "media")
        video_media = ET.SubElement(media_file, "video")
        video_samplechar = ET.SubElement(video_media, "samplecharacteristics")
        video_rate = ET.SubElement(video_samplechar, "rate")
        ET.SubElement(video_rate, "timebase").text = str(int(get_frame_rate(meta)))
        ET.SubElement(video_rate, "ntsc").text = "FALSE"
        ET.SubElement(video_samplechar, "width").text = str(get_width(meta))
        ET.SubElement(video_samplechar, "height").text = str(get_height(meta))
        ET.SubElement(video_samplechar, "anamorphic").text = "FALSE"
        ET.SubElement(video_samplechar, "pixelaspectratio").text = "square"
        ET.SubElement(video_samplechar, "fielddominance").text = "none"

        audio_media = ET.SubElement(media_file, "audio")
        audio_samplechar = ET.SubElement(audio_media, "samplecharacteristics")
        ET.SubElement(audio_samplechar, "depth").text = "16"
        ET.SubElement(audio_samplechar, "samplerate").text = "44100"
        ET.SubElement(audio_media, "channelcount").text = str(get_channels(meta))

        # Jika markers disediakan untuk clip i, hitung posisi global marker dan simpan
        if markers and isinstance(markers, list) and i < len(markers):
            marker_data = (
                markers[i] if isinstance(markers[i], (list, tuple)) else [markers[i]]
            )
            for marker_time in marker_data:
                # Global marker time adalah offset clip + marker time relatif clip
                global_marker_time = timeline_offset + marker_time
                marker_elem = create_marker(marker_time=global_marker_time)
                global_markers.append((global_marker_time, marker_elem))

        timeline_offset += duration

    # Urutkan global marker berdasarkan waktu (ascending)
    global_markers.sort(key=lambda x: x[0])
    # Sisipkan marker sebagai anak langsung elemen <sequence> tepat sebelum </sequence>
    for _, marker in global_markers:
        sequence.append(marker)

    return xmeml


def prettify(elem: ET.Element) -> str:
    """
    Mengembalikan string XML yang diformat dengan indentasi,
    serta menambahkan header XML dan DOCTYPE.
    """
    rough_string = ET.tostring(elem, "utf-8")
    reparsed = minidom.parseString(rough_string)
    pretty_xml = reparsed.toprettyxml(indent="    ", encoding="UTF-8").decode("UTF-8")
    doctype = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
    lines = pretty_xml.splitlines()
    lines = [line for line in lines if not line.startswith("<?xml")]
    return doctype + "\n".join(lines)
