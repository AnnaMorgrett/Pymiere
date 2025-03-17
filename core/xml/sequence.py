import os
import xml.etree.ElementTree as ET
from core.logger import logger
from core.xml.video_part import create_video_part
from core.xml.audio_part import create_audio_part
from core.xml.metadata_info import (
    get_frame_count,
    get_frame_rate,
    TICKS_PER_SECOND,
    seconds_to_timecode,
)
from core.xml.marker import create_marker
import uuid


def create_sequence(
    video_files, metadata_list, timeline_name, markers=None
) -> ET.Element:
    """
    Membuat elemen <sequence> yang menyatukan informasi media (video dan audio),
    beserta properti sequence seperti duration, rate, dan UUID dinamis.
    Juga menghitung WorkOutPoint berdasarkan total durasi.
    """
    total_duration = sum(get_frame_count(meta) for meta in metadata_list)
    ref_rate = get_frame_rate(metadata_list[0])
    total_seconds = total_duration / ref_rate
    work_out_point = int(total_seconds * TICKS_PER_SECOND)

    sequence = ET.Element(
        "sequence",
        {
            "id": f"sequence-{uuid.uuid4()}",
            "TL.SQAudioVisibleBase": "0",
            "TL.SQVideoVisibleBase": "0",
            "TL.SQVisibleBaseTime": "0",
            "TL.SQAVDividerPosition": "0.5",
            "TL.SQHideShyTracks": "0",
            "TL.SQHeaderWidth": "236",
            "Monitor.ProgramZoomOut": "35419991040000",
            "Monitor.ProgramZoomIn": "0",
            "TL.SQTimePerPixel": "0.25773657794526328",
            "MZ.EditLine": "40784808960000",
            "MZ.Sequence.PreviewFrameSizeHeight": "1080",
            "MZ.Sequence.PreviewFrameSizeWidth": "1920",
            "MZ.Sequence.AudioTimeDisplayFormat": "200",
            "MZ.Sequence.PreviewRenderingClassID": "1061109567",
            "MZ.Sequence.PreviewRenderingPresetCodec": "1634755443",
            "MZ.Sequence.PreviewRenderingPresetPath": os.path.join(
                "EncoderPresets",
                "SequencePreview",
                "9678af98-a7b7-4bdb-b477-7ac9c8df4a4e",
                "QuickTime.epr",
            ),
            "MZ.Sequence.PreviewUseMaxRenderQuality": "false",
            "MZ.Sequence.PreviewUseMaxBitDepth": "false",
            "MZ.Sequence.EditingModeGUID": "9678af98-a7b7-4bdb-b477-7ac9c8df4a4e",
            "MZ.Sequence.VideoTimeDisplayFormat": "101",
            "MZ.WorkOutPoint": str(work_out_point),
            "MZ.WorkInPoint": "0",
            "explodedTracks": "true",
        },
    )
    # Generate UUID dinamis untuk elemen sequence
    ET.SubElement(sequence, "uuid").text = str(uuid.uuid4())
    ET.SubElement(sequence, "duration").text = str(total_duration)
    rate_elem = ET.SubElement(sequence, "rate")
    ET.SubElement(rate_elem, "timebase").text = str(int(ref_rate))
    ET.SubElement(rate_elem, "ntsc").text = "FALSE"
    ET.SubElement(sequence, "name").text = timeline_name

    media_elem = ET.SubElement(sequence, "media")
    video_elem = create_video_part(video_files, metadata_list)
    audio_elem = create_audio_part(video_files, metadata_list)
    media_elem.append(video_elem)
    media_elem.append(audio_elem)

    if markers:
        for marker in markers:
            if not isinstance(marker, ET.Element):
                marker_elem = create_marker(marker)
            else:
                marker_elem = marker
            sequence.append(marker_elem)
    logger.debug("Sequence XML element created.")
    return sequence
