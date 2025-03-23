import os
import json
from core.logger import logger

def get_json_path(video_path: str) -> str:
    """
    Tentukan path file JSON dengan membuat subfolder "json" di dalam folder sumber video.
    Jika folder "json" belum ada, maka akan dibuat.
    Nama file JSON akan sama dengan nama file video (tanpa ekstensi) ditambah "_motion.json".
    """
    folder = os.path.dirname(video_path)
    json_folder = os.path.join(folder, "json")
    if not os.path.exists(json_folder):
        try:
            os.makedirs(json_folder, exist_ok=True)
            logger.debug(f"JSON folder created: {json_folder}")
        except Exception:
            logger.exception(f"Failed to create JSON folder: {json_folder}")
    base = os.path.splitext(os.path.basename(video_path))[0]
    return os.path.join(json_folder, base + "_motion.json")

def append_motion_data(video_path: str, motion_data: list, metadata: dict, force_end: bool = False):
    """
    Save motion detection data + metadata to a JSON file.
    JSON structure:
    {
      "video_path": "...",
      "metadata": {...},
      "motion_data": [
        [frame, dx, dy],
        ...
      ]
    }
    Parameter force_end tidak digunakan lagi.
    File JSON disimpan di subfolder "json" di dalam folder sumber video.
    """
    try:
        logger.debug(f"Appending motion data for video: {video_path}")
        output_file = get_json_path(video_path)
        data_to_store = {
            "video_path": video_path,
            "metadata": metadata,
            "motion_data": motion_data
        }
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data_to_store, f)
        logger.debug(f"Motion data successfully written to {output_file}")
    except Exception:
        logger.exception("Error appending motion data to file.")

def load_motion_data(video_path: str):
    """
    Load motion detection data (with metadata) from JSON.
    Returns a dict with keys: video_path, metadata, motion_data.
    File JSON diambil dari subfolder "json" di dalam folder video.
    """
    try:
        logger.debug(f"Loading motion data for video: {video_path}")
        input_file = get_json_path(video_path)
        if not os.path.exists(input_file):
            logger.debug(f"No motion data file found: {input_file}")
            return {}
        with open(input_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        logger.debug(f"Loaded motion data from {input_file}")
        return data
    except Exception:
        logger.exception("Error loading motion data from file.")
        return {}
