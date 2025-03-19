from PySide6.QtGui import QImage
from PySide6.QtCore import QBuffer, QIODevice, QByteArray
import cv2
from core.logger import logger


def convert_frame_to_qimage(frame) -> QImage:
    try:
        if frame.ndim == 2:  # Grayscale
            height, width = frame.shape
            bytes_per_line = width
            qimg = QImage(
                frame.data, width, height, bytes_per_line, QImage.Format_Grayscale8
            )
        elif frame.shape[2] == 3:  # BGR
            height, width, channel = frame.shape
            bytes_per_line = 3 * width
            qimg = QImage(
                frame.data, width, height, bytes_per_line, QImage.Format_RGB888
            ).rgbSwapped()
        elif frame.shape[2] == 4:  # BGRA
            height, width, channel = frame.shape
            bytes_per_line = 4 * width
            qimg = QImage(
                frame.data, width, height, bytes_per_line, QImage.Format_ARGB32
            )
        else:
            qimg = QImage()
        return qimg
    except Exception:
        logger.exception("Error converting frame to QImage.")
        return QImage()


def generate_thumbnail(
    video_path: str, thumb_width: int, thumb_height: int, last_frame: bool = False
) -> QImage:
    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.warning(f"Failed to open video for thumbnail: {video_path}")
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
            logger.warning(f"Failed to read frame from video: {video_path}")
            return QImage()
        qimg = convert_frame_to_qimage(frame)
        qimg = qimg.scaled(thumb_width, thumb_height)
        return qimg
    except Exception:
        logger.exception("Error generating thumbnail.")
        return QImage()


def frames_to_hhmmss(frame_count: int, frame_rate: float) -> str:
    try:
        seconds = frame_count / frame_rate
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    except Exception:
        logger.exception("Error converting frames to HH:MM:SS.")
        return "00:00:00"


def qimage_to_bytes(qimg: QImage) -> bytes:
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    qimg.save(buf, "PNG")
    return bytes(buf.data())


def bytes_to_qimage(img_bytes: bytes) -> QImage:
    ba = QByteArray(img_bytes)
    buf = QBuffer(ba)
    buf.open(QIODevice.ReadOnly)
    qimg = QImage()
    qimg.load(buf, "PNG")
    return qimg
