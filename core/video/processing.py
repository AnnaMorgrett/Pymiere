import cv2
import time
import numpy as np
import torch
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data

class WorkerSignals(QObject):
    progress = Signal(int, float)      # Progress (persentase, FPS)
    finished = Signal(object)          # Hasil akhir
    frameReady = Signal(QImage)        # Frame preview untuk GUI

class VideoProcessingWorker(QRunnable):
    """
    Worker untuk memproses video dengan menggunakan MotionDetector berbasis PyTorch.
    Optimasi:
      - Menggunakan pinned memory dan mixed precision di MotionDetector.
      - Jika GPU tersedia, memanfaatkan CUDA stream untuk eksekusi asinkron.
      - Proses setiap frame (tanpa frame skipping).
    """
    def __init__(self, video_path: str, worker_index: int) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.detector = MotionDetector(device=self.device)

    def run(self) -> None:
        logger.info(f"Starting processing for video: {self.video_path}")
        try:
            cap = cv2.VideoCapture(self.video_path)
            if not cap.isOpened():
                logger.error(f"Failed to open video: {self.video_path}")
                raise Exception(f"Failed to open video: {self.video_path}")

            buffer_data = []
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                total_frames = 1

            frame_idx = 0
            ret, frame = cap.read()
            if ret:
                self.detector.initialize(frame)

            start_time = time.time()
            processed_frames = 0

            # Buat CUDA stream jika menggunakan GPU
            cuda_stream = torch.cuda.Stream() if self.device.type == 'cuda' else None

            while ret:
                if self.stop_flag:
                    logger.warning(f"Stop flag received for {self.video_path}.")
                    break

                # Proses setiap frame; gunakan CUDA stream jika tersedia
                if cuda_stream:
                    with torch.cuda.stream(cuda_stream):
                        dx, dy = self.detector.process_frame(frame)
                else:
                    dx, dy = self.detector.process_frame(frame)
                
                buffer_data.append((frame_idx, dx, dy))
                
                # Emit preview frame untuk GUI
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(qimg)

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (time.time() - start_time + 1e-5)
                self.signals.progress.emit(progress, fps)

                frame_idx += 1
                ret, frame = cap.read()

            cap.release()
            if buffer_data:
                append_motion_data(self.video_path, buffer_data)
            self.signals.progress.emit(100, fps)
            self.signals.finished.emit((self.video_path, None))
        except Exception as e:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
