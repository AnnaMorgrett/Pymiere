import cv2
import time
import numpy as np
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from core.metadata import get_media_metadata
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data

# Live thumbnail buffer threshold in VRAM (e.g., 512 MB)
LIVE_BUFFER_THRESHOLD = 512 * 1024 * 1024

class WorkerSignals(QObject):
    progress = Signal(int, float)      # Emit progress (percentage, FPS)
    finished = Signal(object)          # Emit final result
    frameReady = Signal(QImage)        # Emit QImage for live thumbnail

class VideoProcessingWorker(QRunnable):
    """
    Worker for processing video using GPU decoding (cv2.cudacodec).
    Motion detection is performed per frame on GPU.
    For live thumbnail, decoded frames are buffered until the threshold is reached,
    then the last frame is downloaded for display.
    """
    def __init__(self, video_path: str, worker_index: int, live_thumbnail=True) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.live_thumbnail = live_thumbnail
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.detector = MotionDetector()
        self.live_buffer = []
        self.live_buffer_bytes = 0

    def _estimate_gpu_frame_bytes(self, gpu_frame):
        # Using gpu_frame.size() to get width and height; assume grayscale float32 (4 bytes per pixel)
        width, height = gpu_frame.size()
        return width * height * 4

    def _update_live_thumbnail_buffer(self, gpu_frame):
        frame_size = self._estimate_gpu_frame_bytes(gpu_frame)
        self.live_buffer.append(gpu_frame)
        self.live_buffer_bytes += frame_size

        if self.live_buffer_bytes >= LIVE_BUFFER_THRESHOLD:
            last_frame = self.live_buffer[-1]
            frame_cpu = last_frame.download()
            qimg = convert_frame_to_qimage(frame_cpu)
            self.signals.frameReady.emit(qimg)
            self.live_buffer.clear()
            self.live_buffer_bytes = 0

    def run(self) -> None:
        logger.info(f"Starting processing for video: {self.video_path}")
        try:
            gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
            logger.info("GPU decoding enabled.")
            
            cap_meta = cv2.VideoCapture(self.video_path)
            total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
            cap_meta.release()
            if total_frames <= 0:
                total_frames = 1

            frame_idx = 0
            ret, gpu_frame = gpu_reader.nextFrame()
            if not ret:
                logger.error("Failed to read first frame with GPU decoding.")
                return
            frame = gpu_frame.download()
            self.detector.initialize(frame, frame_index=frame_idx)
            if self.live_thumbnail:
                self._update_live_thumbnail_buffer(gpu_frame)

            start_time = time.time()
            processed_frames = 0
            buffer_data = []

            while ret and not self.stop_flag:
                ret, gpu_frame = gpu_reader.nextFrame()
                if not ret:
                    break
                frame = gpu_frame.download()
                dx, dy = self.detector.process_frame(frame, frame_index=frame_idx)
                buffer_data.append((frame_idx, dx, dy))
                
                if self.live_thumbnail:
                    self._update_live_thumbnail_buffer(gpu_frame)

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (time.time() - start_time + 1e-5)
                self.signals.progress.emit(progress, fps)
                frame_idx += 1

            if self.live_thumbnail and self.live_buffer:
                last_frame = self.live_buffer[-1]
                frame_cpu = last_frame.download()
                qimg = convert_frame_to_qimage(frame_cpu)
                self.signals.frameReady.emit(qimg)
                self.live_buffer.clear()
                self.live_buffer_bytes = 0

            append_motion_data(self.video_path, buffer_data)
            self.signals.progress.emit(100, fps)
            self.signals.finished.emit((self.video_path, None))
        except Exception as e:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
