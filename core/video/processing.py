import cv2
import time
import numpy as np
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data


class WorkerSignals(QObject):
    progress = Signal(int, float)  # Emit progress (persentase, FPS)
    finished = Signal(object)  # Emit hasil akhir
    frameReady = Signal(QImage)  # Emit QImage untuk live thumbnail


class VideoProcessingWorker(QRunnable):
    """
    Worker untuk memproses video menggunakan GPU decoding (cv2.cudacodec).
    Motion detection dilakukan per frame di GPU.
    Untuk live thumbnail, frame terakhir didownload secara periodik (misalnya tiap 5 detik)
    tanpa menggunakan buffer cache GPU.
    """

    def __init__(
        self, video_path: str, worker_index: int, live_thumbnail=True, live_interval=5.0
    ) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.live_thumbnail = live_thumbnail
        self.live_interval = live_interval
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.detector = MotionDetector()
        self.last_live_update = 0

    def run(self) -> None:
        logger.info(f"Starting processing for video: {self.video_path}")
        try:
            gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
            logger.info("GPU decoding diaktifkan.")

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
            self.detector.initialize(frame, frame_index=frame_idx)
            current_time = time.time()
            self.last_live_update = current_time
            if self.live_thumbnail:
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(qimg)

            start_time = current_time
            processed_frames = 0
            buffer_data = []

            while ret and not self.stop_flag:
                ret, gpu_frame = gpu_reader.nextFrame()
                if not ret:
                    break
                frame = gpu_frame.download()
                dx, dy = self.detector.process_frame(frame, frame_index=frame_idx)
                buffer_data.append((frame_idx, dx, dy))

                current_time = time.time()
                if self.live_thumbnail and (
                    current_time - self.last_live_update >= self.live_interval
                ):
                    qimg = convert_frame_to_qimage(frame)
                    self.signals.frameReady.emit(qimg)
                    self.last_live_update = current_time

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (current_time - start_time + 1e-5)
                self.signals.progress.emit(progress, fps)
                frame_idx += 1

            if self.live_thumbnail:
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(qimg)

            append_motion_data(self.video_path, buffer_data)
            self.signals.progress.emit(100, fps)
            self.signals.finished.emit((self.video_path, None))
        except Exception as e:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
