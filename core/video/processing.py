import cv2
import time
import numpy as np
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from core.video.metadata import get_video_metadata
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data

class WorkerSignals(QObject):
    progress = Signal(int, float)      # Emit progress (persentase, FPS)
    finished = Signal(object)          # Emit hasil akhir
    frameReady = Signal(QImage)        # Emit QImage untuk preview video

class VideoProcessingWorker(QRunnable):
    """
    Worker untuk memproses video menggunakan GPU decoding (cv2.cudacodec).
    Motion detection dilakukan menggunakan MotionDetector yang sepenuhnya berjalan di GPU.
    """
    def __init__(self, video_path: str, worker_index: int) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.detector = MotionDetector()

    def run(self) -> None:
        logger.info(f"Memulai processing untuk video: {self.video_path}")
        try:
            # Selalu gunakan GPU decoding
            gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
            logger.info("GPU decoding diaktifkan.")
            
            # Ambil metadata frame untuk progress
            cap_meta = cv2.VideoCapture(self.video_path)
            total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
            cap_meta.release()
            if total_frames <= 0:
                total_frames = 1

            frame_idx = 0
            ret, gpu_frame = gpu_reader.nextFrame()
            if not ret:
                logger.error("Gagal membaca frame pertama dengan GPU decoding.")
                return
            frame = gpu_frame.download()
            logger.debug("Frame pertama berhasil didekode dengan GPU, mendownload frame ke CPU.")
            self.detector.initialize(frame)

            start_time = time.time()
            processed_frames = 0
            buffer_data = []

            while ret and not self.stop_flag:
                ret, gpu_frame = gpu_reader.nextFrame()
                if not ret:
                    break
                frame = gpu_frame.download()
                logger.debug(f"Frame {frame_idx} didekode dengan GPU, mendownload ke CPU.")
                dx, dy = self.detector.process_frame(frame)
                buffer_data.append((frame_idx, dx, dy))
                
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(qimg)

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (time.time() - start_time + 1e-5)
                self.signals.progress.emit(progress, fps)
                frame_idx += 1

            append_motion_data(self.video_path, buffer_data)
            self.signals.progress.emit(100, fps)
            self.signals.finished.emit((self.video_path, None))
        except Exception as e:
            logger.exception(f"Exception dalam processing video: {self.video_path}")
        finally:
            logger.info(f"Selesai processing untuk video: {self.video_path}")
