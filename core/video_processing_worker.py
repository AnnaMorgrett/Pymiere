import cv2
import os
import time
from PySide6.QtCore import Signal
from .base_worker import BaseWorker, BaseWorkerSignals
from .motion_detector import MotionDetector
from core.logger import logger
from typing import Any, Tuple

class VideoProcessingSignals(BaseWorkerSignals):
    # Override progress signal to emit (progress, fps)
    progress = Signal(int, float)  # int -> progress percentage, float -> fps
    finished = Signal(object)

class VideoProcessingWorker(BaseWorker):
    """
    Worker for processing a single video (detecting camera movement).
    A stop_flag is provided to halt processing.
    """
    def __init__(self, video_path: str) -> None:
        super().__init__()
        self.signals = VideoProcessingSignals()
        self.video_path = video_path
        self.stop_flag = False

    def run(self) -> None:
        logger.info(f"Starting processing for video: {self.video_path}")
        try:
            cap = cv2.VideoCapture(self.video_path)
            if not cap.isOpened():
                logger.error(f"Failed to open video: {self.video_path}")
                raise Exception(f"Failed to open video: {self.video_path}")

            detector = MotionDetector()
            raw_data = []
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                total_frames = 1

            frame_idx = 0
            ret, frame = cap.read()
            if ret:
                detector.initialize(frame)

            start_time = time.time()
            processed_frames = 0

            while ret:
                if self.stop_flag:
                    logger.warning(f"Stop flag received for {self.video_path}.")
                    break

                ret, frame = cap.read()
                if not ret:
                    break
                frame_idx += 1
                processed_frames += 1

                dx, dy = detector.process_frame(frame)
                raw_data.append((frame_idx, dx, dy))

                progress = int((frame_idx / total_frames) * 100)
                progress = min(progress, 100)

                elapsed = time.time() - start_time
                fps = processed_frames / elapsed if elapsed > 0 else 0.0

                self.signals.progress.emit(progress, fps)

            cap.release()
            self.signals.progress.emit(100, fps)
            self.signals.finished.emit((self.video_path, raw_data))
        except Exception as e:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
