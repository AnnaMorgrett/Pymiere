import os
import json
from core.logger import logger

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
    """
    try:
        logger.debug(f"Appending motion data for video: {video_path}")
        base, _ = os.path.splitext(video_path)
        output_file = base + "_motion.json"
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
    """
    try:
        logger.debug(f"Loading motion data for video: {video_path}")
        base, _ = os.path.splitext(video_path)
        input_file = base + "_motion.json"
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
