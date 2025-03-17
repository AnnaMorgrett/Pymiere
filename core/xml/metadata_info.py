import os
import urllib.parse

# Konstanta konversi: jumlah ticks per detik
TICKS_PER_SECOND = 254016000000


def get_filename(video_file: str) -> str:
    """Mengembalikan nama file (basename) dari path video."""
    return os.path.basename(video_file)


def get_abs_path(video_file: str) -> str:
    """Mengembalikan path absolut dengan URL escaping."""
    abs_path = os.path.abspath(video_file).replace("\\", "/")
    return "file://localhost/" + urllib.parse.quote(abs_path, safe="/:")


def get_frame_count(meta: dict) -> int:
    """Mengembalikan jumlah frame berdasarkan metadata."""
    return int(meta["frame_count"])


def get_frame_rate(meta: dict) -> float:
    """Mengembalikan frame rate berdasarkan metadata."""
    return float(meta["frame_rate"])


def get_width(meta: dict) -> int:
    """Mengembalikan lebar frame berdasarkan metadata."""
    return int(meta["width"])


def get_height(meta: dict) -> int:
    """Mengembalikan tinggi frame berdasarkan metadata."""
    return int(meta["height"])


def get_channels(meta: dict) -> int:
    """Mengembalikan jumlah channel audio berdasarkan metadata."""
    return int(meta["channels"])


def seconds_to_timecode(seconds: float, fps: float) -> str:
    """Mengonversi waktu (detik) ke format timecode (hh:mm:ss:ff)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    frames = int(round((seconds - int(seconds)) * fps))
    return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"
