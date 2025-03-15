import os
from pymediainfo import MediaInfo
from core.logger import logger


def get_media_metadata(filepath: str) -> dict:
    normalized_filepath = os.path.normpath(filepath).replace("\\", "/")
    logger.debug(f"Extracting metadata for {normalized_filepath}")
    media_info = MediaInfo.parse(normalized_filepath)
    video_track = None
    audio_track = None

    # Cari track video dan audio
    for track in media_info.tracks:
        if track.track_type == "Video" and video_track is None:
            video_track = track
        elif track.track_type == "Audio" and audio_track is None:
            audio_track = track

    if video_track is None:
        logger.warning(f"No video track found in {normalized_filepath}")
        raise Exception("No video track found in " + normalized_filepath)

    if not video_track.frame_count:
        logger.warning(f"Frame count is missing in video track for {normalized_filepath}")
        raise Exception("Frame count missing in " + normalized_filepath)
    frame_count = int(video_track.frame_count)

    if not video_track.frame_rate:
        logger.warning(f"Frame rate is missing in video track for {normalized_filepath}")
        raise Exception("Frame rate missing in " + normalized_filepath)
    frame_rate = float(video_track.frame_rate)

    if not video_track.width:
        logger.warning(f"Width is missing in video track for {normalized_filepath}")
        raise Exception("Width missing in " + normalized_filepath)
    if not video_track.height:
        logger.warning(f"Height is missing in video track for {normalized_filepath}")
        raise Exception("Height missing in " + normalized_filepath)
    width = int(video_track.width)
    height = int(video_track.height)

    if audio_track is None:
        logger.warning(f"No audio track found in {normalized_filepath}")
        raise Exception("No audio track found in " + normalized_filepath)

    # Cek atribut channels; jika tidak ada, coba channel_s
    channels = None
    if hasattr(audio_track, "channels") and audio_track.channels:
        channels = int(audio_track.channels)
    elif hasattr(audio_track, "channel_s") and audio_track.channel_s:
        channels = int(audio_track.channel_s)

    if channels is None:
        logger.warning(f"Audio channels missing in {normalized_filepath}")
        raise Exception("Audio channels missing in " + normalized_filepath)

    data = {
        "frame_count": frame_count,
        "frame_rate": frame_rate,
        "width": width,
        "height": height,
        "channels": channels,
    }
    logger.debug(f"Metadata for {normalized_filepath}: {data}")
    return data
