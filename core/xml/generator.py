from core.xml.wrapper import create_wrapper, prettify
from core.xml.sequence import create_sequence
from core.logger import logger

def create_timeline_xml(video_files, metadata_list, timeline_name, markers=None):
    """
    Menghasilkan XML timeline lengkap dengan wrapper, sequence, media video/audio, dan marker.
    """
    logger.debug("Creating timeline XML with audio (Adobe Premiere format).")
    xmeml = create_wrapper()
    sequence = create_sequence(video_files, metadata_list, timeline_name, markers)
    xmeml.append(sequence)
    return xmeml
