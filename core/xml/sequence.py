import os
import xml.etree.ElementTree as ET
from core.logger import logger
from core.xml.video_part import create_video_part
from core.xml.audio_part import create_audio_part
from core.xml.metadata_info import get_frame_count, get_frame_rate
from core.xml.marker import create_marker

def create_sequence(video_files, metadata_list, timeline_name, markers=None) -> ET.Element:
    total_duration = sum(get_frame_count(meta) for meta in metadata_list)
    ref_rate = get_frame_rate(metadata_list[0])
    sequence = ET.Element("sequence", {
        "id": "sequence-1",
        "TL.SQAudioVisibleBase": "0",
        "TL.SQVideoVisibleBase": "0",
        "TL.SQVisibleBaseTime": "0",
        "TL.SQAVDividerPosition": "0.5",
        "TL.SQHideShyTracks": "0",
        "TL.SQHeaderWidth": "236",
        "Monitor.ProgramZoomOut": "35419991040000",  # Sesuaikan jika perlu
        "Monitor.ProgramZoomIn": "0",
        "TL.SQTimePerPixel": "0.25773657794526328",
        "MZ.EditLine": "40784808960000",
        "MZ.Sequence.PreviewFrameSizeHeight": "1080",
        "MZ.Sequence.PreviewFrameSizeWidth": "1920",
        "MZ.Sequence.AudioTimeDisplayFormat": "200",
        "MZ.Sequence.PreviewRenderingClassID": "1061109567",
        "MZ.Sequence.PreviewRenderingPresetCodec": "1634755443",
        "MZ.Sequence.PreviewRenderingPresetPath": os.path.join("EncoderPresets", "SequencePreview", "9678af98-a7b7-4bdb-b477-7ac9c8df4a4e", "QuickTime.epr"),
        "MZ.Sequence.PreviewUseMaxRenderQuality": "false",
        "MZ.Sequence.PreviewUseMaxBitDepth": "false",
        "MZ.Sequence.EditingModeGUID": "9678af98-a7b7-4bdb-b477-7ac9c8df4a4e",
        "MZ.Sequence.VideoTimeDisplayFormat": "101",
        "MZ.WorkOutPoint": str(total_duration * 10160640000),
        "MZ.WorkInPoint": "0",
        "explodedTracks": "true"
    })
    ET.SubElement(sequence, "uuid").text = "f733d110-354a-49d3-a89d-3d1028f31ea0"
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
            # Jika marker bukan elemen XML, konversi menggunakan create_marker()
            if not isinstance(marker, ET.Element):
                marker_elem = create_marker(marker)
            else:
                marker_elem = marker
            sequence.append(marker_elem)
    logger.debug("Sequence element created.")
    return sequence
