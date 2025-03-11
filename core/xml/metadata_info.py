import os
import urllib.parse

def get_filename(video_file: str) -> str:
    return os.path.basename(video_file)

def get_abs_path(video_file: str) -> str:
    abs_path = os.path.abspath(video_file).replace("\\", "/")
    return "file://localhost/" + urllib.parse.quote(abs_path, safe="/:")

def get_frame_count(meta: dict) -> int:
    return int(meta["frame_count"])

def get_frame_rate(meta: dict) -> float:
    return float(meta["frame_rate"])

def get_width(meta: dict) -> int:
    return int(meta["width"])

def get_height(meta: dict) -> int:
    return int(meta["height"])

def get_channels(meta: dict) -> int:
    return int(meta["channels"])
