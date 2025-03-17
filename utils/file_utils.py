import cv2
import numpy as np
from PySide6.QtGui import QImage
from core.logger import logger
from PySide6.QtCore import QBuffer, QIODevice


def convert_frame_to_qimage(frame: np.ndarray) -> QImage:
    """
    Convert a video frame (numpy array) to a QImage.
    Supports grayscale, BGR, and BGRA image formats.
    """
    try:
        # Removed high-frequency debug logs
        if frame.ndim == 2:  # Grayscale image
            height, width = frame.shape
            bytes_per_line = width
            qimg = QImage(
                frame.data, width, height, bytes_per_line, QImage.Format_Grayscale8
            )
        elif frame.shape[2] == 3:  # Color image (BGR)
            height, width, channel = frame.shape
            bytes_per_line = 3 * width
            # Convert BGR to RGB for proper display
            qimg = QImage(
                frame.data, width, height, bytes_per_line, QImage.Format_RGB888
            ).rgbSwapped()
        elif frame.shape[2] == 4:  # Image with alpha channel (BGRA)
            height, width, channel = frame.shape
            bytes_per_line = 4 * width
            qimg = QImage(
                frame.data, width, height, bytes_per_line, QImage.Format_ARGB32
            )
        else:
            qimg = QImage()
        return qimg
    except Exception as e:
        logger.exception("Error converting frame to QImage.")
        return QImage()


def generate_thumbnail(
    video_path: str, thumb_width: int, thumb_height: int, last_frame: bool = False
) -> QImage:
    """
    Generate a thumbnail image for the given video.
    If last_frame is True, capture the last frame; otherwise, capture the first frame.
    The thumbnail is scaled to the provided dimensions.
    """
    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.warning(
                f"Failed to open video: {video_path} for thumbnail generation."
            )
            return QImage()
        frame = None
        if last_frame:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames - 1)
            ret, frame = cap.read()
        else:
            ret, frame = cap.read()
        cap.release()
        if not ret or frame is None:
            logger.warning(f"Failed to read frame from video: {video_path}.")
            return QImage()
        qimg = convert_frame_to_qimage(frame)
        qimg = qimg.scaled(thumb_width, thumb_height)
        return qimg
    except Exception as e:
        logger.exception("Error generating thumbnail.")
        return QImage()


def frames_to_hhmmss(frame_count: int, frame_rate: float) -> str:
    """
    Convert a frame count and frame rate to a time string in HH:MM:SS format.
    """
    try:
        seconds = frame_count / frame_rate
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        time_str = f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return time_str
    except Exception as e:
        logger.exception("Error converting frames to time string.")
        return "00:00:00"


def qimage_to_bytes(qimg: QImage) -> bytes:
    """
    Encode a QImage to PNG bytes.
    """
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    qimg.save(buf, "PNG")
    return bytes(buf.data())
