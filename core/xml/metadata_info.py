import os
import urllib.parse

def get_filename(video_file: str) -> str:
    """
    Return the filename (basename) from the video file path.
    """
    return os.path.basename(video_file)

def get_abs_path(video_file: str) -> str:
    """
    Return the absolute path with URL escaping.
    Example: file://localhost/C:/Users/Karma/pymiere/media/Sample.mp4
    """
    abs_path = os.path.abspath(video_file).replace("\\", "/")
    return "file://localhost/" + urllib.parse.quote(abs_path, safe="/:")

def get_frame_count(meta: dict) -> int:
    """
    Return the frame count from metadata.
    """
    return int(meta["frame_count"])

def get_frame_rate(meta: dict) -> float:
    """
    Return the frame rate from metadata.
    """
    return float(meta["frame_rate"])

def get_width(meta: dict) -> int:
    """
    Return the frame width from metadata.
    """
    return int(meta["width"])

def get_height(meta: dict) -> int:
    """
    Return the frame height from metadata.
    """
    return int(meta["height"])

def get_channels(meta: dict) -> int:
    """
    Return the number of audio channels from metadata.
    """
    return int(meta["channels"])
