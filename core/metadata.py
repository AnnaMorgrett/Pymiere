from pymediainfo import MediaInfo
from core.logger import logger


def get_media_metadata(filepath: str) -> dict:
    logger.debug(f"Extracting metadata for {filepath}")
    media_info = MediaInfo.parse(filepath)
    video_track = None
    audio_track = None

    # Cari track video dan audio
    for track in media_info.tracks:
        if track.track_type == "Video" and video_track is None:
            video_track = track
        elif track.track_type == "Audio" and audio_track is None:
            audio_track = track

    if video_track is None:
        logger.warning(f"No video track found in {filepath}")
        raise Exception("No video track found in " + filepath)

    if not video_track.frame_count:
        logger.warning(f"Frame count is missing in video track for {filepath}")
        raise Exception("Frame count missing in " + filepath)
    frame_count = int(video_track.frame_count)

    if not video_track.frame_rate:
        logger.warning(f"Frame rate is missing in video track for {filepath}")
        raise Exception("Frame rate missing in " + filepath)
    frame_rate = float(video_track.frame_rate)

    if not video_track.width:
        logger.warning(f"Width is missing in video track for {filepath}")
        raise Exception("Width missing in " + filepath)
    if not video_track.height:
        logger.warning(f"Height is missing in video track for {filepath}")
        raise Exception("Height missing in " + filepath)
    width = int(video_track.width)
    height = int(video_track.height)

    if audio_track is None:
        logger.warning(f"No audio track found in {filepath}")
        raise Exception("No audio track found in " + filepath)

    # Cek atribut channels; jika tidak ada, coba channel_s
    channels = None
    if hasattr(audio_track, "channels") and audio_track.channels:
        channels = int(audio_track.channels)
    elif hasattr(audio_track, "channel_s") and audio_track.channel_s:
        channels = int(audio_track.channel_s)

    if channels is None:
        logger.warning(f"Audio channels missing in {filepath}")
        raise Exception("Audio channels missing in " + filepath)

    data = {
        "frame_count": frame_count,
        "frame_rate": frame_rate,
        "width": width,
        "height": height,
        "channels": channels,
    }
    logger.debug(f"Metadata for {filepath}: {data}")
    return data
