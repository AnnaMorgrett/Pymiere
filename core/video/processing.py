import cv2
import time
import numpy as np
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import save_motion_data  # Tambahan: Import untuk menyimpan data

class WorkerSignals(QObject):
    progress = Signal(int, float)
    finished = Signal(object)
    frameReady = Signal(QImage)

class VideoProcessingWorker(QRunnable):
    def __init__(self, video_path: str, worker_index: int, frame_skip: int = 5) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.frame_skip = frame_skip
        self.stop_flag = False
        self.signals = WorkerSignals()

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

                dx, dy = detector.process_frame(frame)
                raw_data.append((frame_idx, dx, dy))

                progress = int((frame_idx / total_frames) * 100)
                progress = min(progress, 100)
                elapsed = time.time() - start_time
                fps = processed_frames / elapsed if elapsed > 0 else 0.0
                self.signals.progress.emit(progress, fps)

                if frame_idx % self.frame_skip == 0:
                    qimg = convert_frame_to_qimage(frame)
                    self.signals.frameReady.emit(qimg)

                processed_frames += 1
                frame_idx += 1
                ret, frame = cap.read()

            cap.release()
            self.signals.progress.emit(100, fps)

            # Simpan data motion yang sudah dikumpulkan ke file .txt
            save_motion_data(self.video_path, raw_data)

            # Emit hasil untuk sinyal finished (untuk kompatibilitas)
            self.signals.finished.emit((self.video_path, raw_data))

        except Exception as e:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
