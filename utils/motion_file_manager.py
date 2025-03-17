import os
import json
from core.logger import logger


def append_motion_data(video_path: str, motion_data: list):
    """
    Save motion detection data to a JSON file.
    The file is named based on the video file (e.g., "video.mp4" becomes "video_motion.json").
    """
    try:
        logger.debug(f"Appending motion data for video: {video_path}.")
        base, _ = os.path.splitext(video_path)
        output_file = base + "_motion.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(motion_data, f)
        logger.debug(f"Motion data successfully written to {output_file}.")
    except Exception as e:
        logger.exception("Error appending motion data to file.")


def load_motion_data(video_path: str):
    """
    Load motion detection data from a JSON file.
    Returns a dictionary mapping frame numbers to (dx, dy) tuples.
    """
    try:
        logger.debug(f"Loading motion data for video: {video_path}.")
        base, _ = os.path.splitext(video_path)
        input_file = base + "_motion.json"
        if not os.path.exists(input_file):
            logger.debug(f"No motion data file found: {input_file}.")
            return {}
        with open(input_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Convert the stored list to a dictionary mapping frame index to (dx, dy)
        motion_dict = {frame: (dx, dy) for frame, dx, dy in data}
        logger.debug(f"Loaded motion data with {len(motion_dict)} entries.")
        return motion_dict
    except Exception as e:
        logger.exception("Error loading motion data from file.")
        return {}
