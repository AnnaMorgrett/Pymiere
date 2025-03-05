import os
from pymediainfo import MediaInfo
from core.logger import logger
from typing import Dict, Any

def get_video_metadata(filepath: str) -> Dict[str, Any]:
    """
    Extract video metadata using pymediainfo.
    Returns a dictionary containing frame_count, frame_rate, width, height, channels.
    """
    logger.debug(f"Extracting metadata for {filepath}")
    media_info = MediaInfo.parse(filepath)
    video_track = None
    audio_track = None
    for track in media_info.tracks:
        if track.track_type == "Video" and video_track is None:
            video_track = track
        elif track.track_type == "Audio" and audio_track is None:
            audio_track = track

    if video_track is None:
        logger.warning(f"No video track found in {filepath}")
        raise Exception("No video track found in " + filepath)

    try:
        frame_count = int(video_track.frame_count)
    except Exception:
        frame_count = 0
    try:
        frame_rate = float(video_track.frame_rate)
    except Exception:
        frame_rate = 25.0
    try:
        width = int(video_track.width)
        height = int(video_track.height)
    except Exception:
        width, height = 1920, 1080

    if audio_track:
        try:
            channels = int(audio_track.channels)
        except Exception:
            channels = 2
    else:
        channels = 2

    data = {
        "frame_count": frame_count,
        "frame_rate": frame_rate,
        "width": width,
        "height": height,
        "channels": channels,
    }
    logger.debug(f"Metadata for {filepath}: {data}")
    return data
