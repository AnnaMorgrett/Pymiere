import os
import urllib.parse

def get_filename(video_file: str) -> str:
    """
    Mengembalikan nama file (basename) dari path video.
    """
    return os.path.basename(video_file)

def get_abs_path(video_file: str) -> str:
    """
    Mengembalikan path absolut dengan URL-escape.
    Contoh: file://localhost/C:/Users/Karma/pymiere/media/Sample.mp4
    """
    abs_path = os.path.abspath(video_file).replace("\\", "/")
    return "file://localhost/" + urllib.parse.quote(abs_path, safe="/:")

def get_frame_count(meta: dict) -> int:
    """
    Mengembalikan jumlah frame dari metadata.
    """
    return int(meta["frame_count"])

def get_frame_rate(meta: dict) -> float:
    """
    Mengembalikan frame rate dari metadata.
    """
    return float(meta["frame_rate"])

def get_width(meta: dict) -> int:
    """
    Mengembalikan lebar frame dari metadata.
    """
    return int(meta["width"])

def get_height(meta: dict) -> int:
    """
    Mengembalikan tinggi frame dari metadata.
    """
    return int(meta["height"])

def get_channels(meta: dict) -> int:
    """
    Mengembalikan jumlah channel audio dari metadata.
    """
    return int(meta["channels"])
