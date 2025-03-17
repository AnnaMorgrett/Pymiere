# import os
import xml.etree.ElementTree as ET
from core.logger import logger
from core.xml.metadata_info import (
    get_filename,
    get_abs_path,
    get_frame_count,
    get_frame_rate,
    get_width,
    get_height,
    seconds_to_timecode,
    TICKS_PER_SECOND,
)


def create_video_part(video_files, metadata_list) -> ET.Element:
    """
    Membuat elemen <video> yang mencakup format, codec, dan track clip video.
    pproTicksIn dan pproTicksOut dihitung berdasarkan posisi clip (dalam detik).
    """
    video_elem = ET.Element("video")
    format_elem = ET.SubElement(video_elem, "format")
    sample_char = ET.SubElement(format_elem, "samplecharacteristics")
    ref_rate = get_frame_rate(metadata_list[0])
    rate_elem = ET.SubElement(sample_char, "rate")
    ET.SubElement(rate_elem, "timebase").text = str(int(ref_rate))
    ET.SubElement(rate_elem, "ntsc").text = "FALSE"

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

    track_elem = ET.Element(
        "track",
        {
            "TL.SQTrackShy": "0",
            "TL.SQTrackExpandedHeight": "25",
            "TL.SQTrackExpanded": "0",
            "MZ.TrackTargeted": "1",
        },
    )
    timeline_offset = 0
    for i, video_file in enumerate(video_files):
        meta = metadata_list[i]
        duration = get_frame_count(meta)
        clipitem = ET.SubElement(track_elem, "clipitem", {"id": f"clipitem-{i+1}"})
        ET.SubElement(clipitem, "masterclipid").text = f"masterclip-{i+1}"
        ET.SubElement(clipitem, "name").text = get_filename(video_file)
        ET.SubElement(clipitem, "enabled").text = "TRUE"
        ET.SubElement(clipitem, "duration").text = str(duration)
        clip_rate = ET.SubElement(clipitem, "rate")
        ET.SubElement(clip_rate, "timebase").text = str(int(ref_rate))
        ET.SubElement(clip_rate, "ntsc").text = "FALSE"
        ET.SubElement(clipitem, "start").text = str(timeline_offset)
        ET.SubElement(clipitem, "end").text = str(timeline_offset + duration)
        ET.SubElement(clipitem, "in").text = "0"
        ET.SubElement(clipitem, "out").text = str(duration)
        # Hitung ticks untuk clip video
        seconds_in = timeline_offset / ref_rate
        seconds_out = (timeline_offset + duration) / ref_rate
        ticks_in = int(seconds_in * TICKS_PER_SECOND)
        ticks_out = int(seconds_out * TICKS_PER_SECOND)
        ET.SubElement(clipitem, "pproTicksIn").text = str(ticks_in)
        ET.SubElement(clipitem, "pproTicksOut").text = str(ticks_out)
        ET.SubElement(clipitem, "alphatype").text = "none"
        ET.SubElement(clipitem, "pixelaspectratio").text = "square"
        ET.SubElement(clipitem, "anamorphic").text = "FALSE"
        file_elem = ET.SubElement(clipitem, "file", {"id": f"file-{i+1}"})
        ET.SubElement(file_elem, "name").text = get_filename(video_file)
        ET.SubElement(file_elem, "pathurl").text = get_abs_path(video_file)
        file_rate = ET.SubElement(file_elem, "rate")
        ET.SubElement(file_rate, "timebase").text = str(int(get_frame_rate(meta)))
        ET.SubElement(file_rate, "ntsc").text = "FALSE"
        ET.SubElement(file_elem, "duration").text = str(duration)
        timecode_elem = ET.SubElement(file_elem, "timecode")
        tc_rate = ET.SubElement(timecode_elem, "rate")
        ET.SubElement(tc_rate, "timebase").text = str(int(ref_rate))
        ET.SubElement(tc_rate, "ntsc").text = "FALSE"
        time_seconds = timeline_offset / ref_rate
        timecode_str = seconds_to_timecode(time_seconds, ref_rate)
        ET.SubElement(timecode_elem, "string").text = timecode_str
        ET.SubElement(timecode_elem, "frame").text = str(timeline_offset)
        ET.SubElement(timecode_elem, "displayformat").text = "NDF"
        timeline_offset += duration
        logger.debug(
            f"Video part: Added clip for video {video_file} with duration {duration}."
        )
    video_elem.append(track_elem)
    logger.debug("Video part XML element created.")
    return video_elem
