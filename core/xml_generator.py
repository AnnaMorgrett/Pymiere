import os
import urllib.parse
import xml.etree.ElementTree as ET
from xml.dom import minidom
from core.logger import logger
from typing import List, Dict, Any, Optional

def create_timeline_xml(
    video_files: List[str],
    metadata_list: List[Dict[str, Any]],
    timeline_name: str,
    markers: Optional[List[int]] = None
) -> ET.Element:
    """
    Create an xmeml timeline XML using the provided video files and metadata.
    The markers (if any) are placed in the global timeline.
    """
    logger.debug(f"Creating timeline XML for {timeline_name}")
    ref_rate = metadata_list[0]["frame_rate"]
    xmeml = ET.Element("xmeml", version="4")

    sequence = ET.SubElement(xmeml, "sequence", {"id": "sequence-1"})
    ET.SubElement(sequence, "uuid").text = "dc73a6ad-4ab3-4b79-99d7-77c9c24c83d0"
    total_duration = sum(meta["frame_count"] for meta in metadata_list)
    ET.SubElement(sequence, "duration").text = str(total_duration)

    rate_elem = ET.SubElement(sequence, "rate")
    ET.SubElement(rate_elem, "timebase").text = str(ref_rate)
    ET.SubElement(rate_elem, "ntsc").text = "FALSE"

    ET.SubElement(sequence, "name").text = timeline_name

    media_elem = ET.SubElement(sequence, "media")
    video_elem = ET.SubElement(media_elem, "video")

    # Format block
    format_elem = ET.SubElement(video_elem, "format")
    sample_char = ET.SubElement(format_elem, "samplecharacteristics")
    first_meta = metadata_list[0]
    ET.SubElement(sample_char, "width").text = str(first_meta["width"])
    ET.SubElement(sample_char, "height").text = str(first_meta["height"])
    ET.SubElement(sample_char, "pixelaspectratio").text = "square"

    rate_elem2 = ET.SubElement(sample_char, "rate")
    ET.SubElement(rate_elem2, "timebase").text = str(ref_rate)
    ET.SubElement(rate_elem2, "ntsc").text = "FALSE"

    ET.SubElement(sample_char, "anamorphic").text = "FALSE"
    ET.SubElement(sample_char, "fielddominance").text = "none"
    ET.SubElement(sample_char, "colordepth").text = "24"

    # One track with clip items
    track_elem = ET.SubElement(video_elem, "track")
    clip_index = 1
    timeline_offset = 0
    for i, video_file in enumerate(video_files):
        meta = metadata_list[i]
        duration = meta["frame_count"]
        clipitem_id = f"clipitem-{clip_index}"
        clipitem = ET.SubElement(track_elem, "clipitem", id=clipitem_id)
        ET.SubElement(clipitem, "name").text = os.path.basename(video_file)
        ET.SubElement(clipitem, "enabled").text = "TRUE"
        ET.SubElement(clipitem, "duration").text = str(duration)

        clip_rate = ET.SubElement(clipitem, "rate")
        ET.SubElement(clip_rate, "timebase").text = str(ref_rate)
        ET.SubElement(clip_rate, "ntsc").text = "FALSE"

        ET.SubElement(clipitem, "start").text = str(timeline_offset)
        ET.SubElement(clipitem, "end").text = str(timeline_offset + duration)
        ET.SubElement(clipitem, "in").text = "0"
        ET.SubElement(clipitem, "out").text = str(duration)

        file_elem = ET.SubElement(clipitem, "file", id=f"file-{clip_index}")
        ET.SubElement(file_elem, "duration").text = str(duration)

        file_rate = ET.SubElement(file_elem, "rate")
        ET.SubElement(file_rate, "timebase").text = str(ref_rate)
        ET.SubElement(file_rate, "ntsc").text = "FALSE"

        ET.SubElement(file_elem, "name").text = os.path.basename(video_file)
        abs_path = os.path.abspath(video_file).replace("\\", "/")
        pathurl = "file://localhost/" + urllib.parse.quote(abs_path, safe="/:")
        ET.SubElement(file_elem, "pathurl").text = pathurl

        # Timecode block
        timecode_elem = ET.SubElement(file_elem, "timecode")
        ET.SubElement(timecode_elem, "string").text = "00:00:00:00"
        ET.SubElement(timecode_elem, "displayformat").text = "NDF"
        tc_rate = ET.SubElement(timecode_elem, "rate")
        ET.SubElement(tc_rate, "timebase").text = str(ref_rate)
        ET.SubElement(tc_rate, "ntsc").text = "FALSE"

        # Media block
        media_file = ET.SubElement(file_elem, "media")
        video_media = ET.SubElement(media_file, "video")
        ET.SubElement(video_media, "duration").text = str(duration)
        video_samplechar = ET.SubElement(video_media, "samplecharacteristics")
        video_rate = ET.SubElement(video_samplechar, "rate")
        ET.SubElement(video_rate, "timebase").text = str(ref_rate)
        ET.SubElement(video_rate, "ntsc").text = "FALSE"
        ET.SubElement(video_samplechar, "width").text = str(meta["width"])
        ET.SubElement(video_samplechar, "height").text = str(meta["height"])
        ET.SubElement(video_samplechar, "anamorphic").text = "FALSE"
        ET.SubElement(video_samplechar, "pixelaspectratio").text = "square"
        ET.SubElement(video_samplechar, "fielddominance").text = "none"

        audio_media = ET.SubElement(media_file, "audio")
        audio_samplechar = ET.SubElement(audio_media, "samplecharacteristics")
        ET.SubElement(audio_samplechar, "depth").text = "16"
        ET.SubElement(audio_samplechar, "samplerate").text = "44100"
        ET.SubElement(audio_media, "channelcount").text = str(meta.get("channels", 2))

        timeline_offset += duration
        clip_index += 1

    # Add global markers if any
    if markers:
        for m in markers:
            marker_elem = ET.SubElement(sequence, "marker")
            ET.SubElement(marker_elem, "comment").text = ""
            ET.SubElement(marker_elem, "name").text = ""
            ET.SubElement(marker_elem, "in").text = str(m)
            ET.SubElement(marker_elem, "out").text = "-1"

    return xmeml

def prettify(elem: ET.Element) -> str:
    """
    Return a pretty-printed XML string for the Element.
    """
    rough_string = ET.tostring(elem, "utf-8")
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="    ", encoding="UTF-8").decode("UTF-8")
