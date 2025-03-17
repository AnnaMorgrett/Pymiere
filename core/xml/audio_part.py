import os
import xml.etree.ElementTree as ET
from core.logger import logger
from core.xml.metadata_info import (
    get_filename,
    get_abs_path,
    get_frame_count,
    get_frame_rate,
    seconds_to_timecode,
    TICKS_PER_SECOND,
)


def create_audio_part(video_files, metadata_list) -> ET.Element:
    """
    Membuat elemen <audio> yang mencakup format, output, dan track clip audio.
    Perhitungan pproTicksOut didasarkan pada posisi akhir clip (dalam detik) dikalikan TICKS_PER_SECOND.
    """
    logger.debug("Creating audio part XML element.")
    audio_elem = ET.Element("audio")
    ET.SubElement(audio_elem, "numOutputChannels").text = "2"
    format_elem = ET.SubElement(audio_elem, "format")
    sample_char = ET.SubElement(format_elem, "samplecharacteristics")
    ET.SubElement(sample_char, "depth").text = "16"
    ET.SubElement(sample_char, "samplerate").text = "44100"

    outputs_elem = ET.SubElement(audio_elem, "outputs")
    for i in range(1, 3):
        group = ET.SubElement(outputs_elem, "group")
        ET.SubElement(group, "index").text = str(i)
        ET.SubElement(group, "numchannels").text = "1"
        ET.SubElement(group, "downmix").text = "0"
        channel = ET.SubElement(group, "channel")
        ET.SubElement(channel, "index").text = str(i)

    track_elem = ET.Element(
        "track",
        {
            "TL.SQTrackAudioKeyframeStyle": "0",
            "TL.SQTrackShy": "0",
            "TL.SQTrackExpandedHeight": "25",
            "TL.SQTrackExpanded": "0",
            "MZ.TrackTargeted": "1",
            "PannerCurrentValue": "0.5",
        },
    )
    timeline_offset = 0
    ref_rate = get_frame_rate(metadata_list[0])
    for i, video_file in enumerate(video_files):
        meta = metadata_list[i]
        duration = get_frame_count(meta)
        clipitem = ET.SubElement(
            track_elem, "clipitem", {"id": f"clipitem-audio-{i+1}"}
        )
        ET.SubElement(clipitem, "masterclipid").text = f"masterclip-audio-{i+1}"
        ET.SubElement(clipitem, "name").text = get_filename(video_file)
        ET.SubElement(clipitem, "enabled").text = "TRUE"
        ET.SubElement(clipitem, "duration").text = str(duration)
        rate_elem = ET.SubElement(clipitem, "rate")
        ET.SubElement(rate_elem, "timebase").text = str(int(ref_rate))
        ET.SubElement(rate_elem, "ntsc").text = "FALSE"
        ET.SubElement(clipitem, "start").text = str(timeline_offset)
        ET.SubElement(clipitem, "end").text = str(timeline_offset + duration)
        ET.SubElement(clipitem, "in").text = "0"
        ET.SubElement(clipitem, "out").text = str(duration)
        # Hitung ticks berdasarkan posisi akhir clip (dalam detik)
        seconds_end = (timeline_offset + duration) / ref_rate
        ticks_out = int(seconds_end * TICKS_PER_SECOND)
        ET.SubElement(clipitem, "pproTicksIn").text = "0"
        ET.SubElement(clipitem, "pproTicksOut").text = str(ticks_out)
        file_elem = ET.SubElement(clipitem, "file", {"id": f"file-audio-{i+1}"})
        ET.SubElement(file_elem, "name").text = get_filename(video_file)
        ET.SubElement(file_elem, "pathurl").text = get_abs_path(video_file)
        file_rate = ET.SubElement(file_elem, "rate")
        ET.SubElement(file_rate, "timebase").text = str(int(ref_rate))
        ET.SubElement(file_rate, "ntsc").text = "FALSE"
        ET.SubElement(file_elem, "duration").text = str(duration)
        timecode_elem = ET.SubElement(file_elem, "timecode")
        tc_rate = ET.SubElement(timecode_elem, "rate")
        ET.SubElement(tc_rate, "timebase").text = str(int(ref_rate))
        ET.SubElement(tc_rate, "ntsc").text = "FALSE"
        # Hitung timecode berdasarkan timeline_offset (dalam detik)
        time_seconds = timeline_offset / ref_rate
        timecode_str = seconds_to_timecode(time_seconds, ref_rate)
        ET.SubElement(timecode_elem, "string").text = timecode_str
        ET.SubElement(timecode_elem, "frame").text = str(timeline_offset)
        ET.SubElement(timecode_elem, "displayformat").text = "NDF"
        timeline_offset += duration
        logger.debug(
            f"Audio part: Added clip for video {video_file} with duration {duration}."
        )
    audio_elem.append(track_elem)
    logger.debug("Audio part XML element created.")
    return audio_elem
