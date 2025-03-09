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

GPU_DECODE_LOGGED = False
CPU_DECODE_LOGGED = False

class WorkerSignals(QObject):
    progress = Signal(int, float)      # Emit progress (persentase, FPS)
    finished = Signal(object)          # Emit hasil akhir
    frameReady = Signal(QImage)        # Emit QImage untuk preview video

class VideoProcessingWorker(QRunnable):
    """
    Worker untuk memproses video menggunakan GPU decoding (cv2.cudacodec) jika tersedia.
    Motion detection dilakukan di GPU (Cupy).
    """
    def __init__(self, video_path: str, worker_index: int) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.detector = MotionDetector()

    def run(self) -> None:
        logger.info(f"Starting processing for video: {self.video_path}")
        global GPU_DECODE_LOGGED, CPU_DECODE_LOGGED

        try:
            use_gpu_decode = False
            try:
                gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
                use_gpu_decode = True
                if not GPU_DECODE_LOGGED:
                    logger.debug("VideoProcessing: GPU decoding diaktifkan.")
                    GPU_DECODE_LOGGED = True
            except Exception as e:
                if not CPU_DECODE_LOGGED:
                    logger.debug("VideoProcessing: GPU decoding tidak tersedia, fallback ke CPU.")
                    CPU_DECODE_LOGGED = True
                cap = cv2.VideoCapture(self.video_path)

            cap_meta = cv2.VideoCapture(self.video_path)
            total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
            cap_meta.release()
            if total_frames <= 0:
                total_frames = 1

            frame_idx = 0
            if use_gpu_decode:
                ret, gpu_frame = gpu_reader.nextFrame()
                if ret:
                    frame = gpu_frame.download()
                    self.detector.initialize(frame)
                else:
                    logger.error("Failed to read first frame using GPU decoding.")
                    return
            else:
                ret, frame = cap.read()
                if ret:
                    self.detector.initialize(frame)
                else:
                    logger.error("Failed to read first frame using CPU decoding.")
                    return

            start_time = time.time()
            processed_frames = 0
            buffer_data = []

            while ret:
                if self.stop_flag:
                    logger.warning(f"Stop flag received for {self.video_path}.")
                    break

                if use_gpu_decode:
                    ret, gpu_frame = gpu_reader.nextFrame()
                    if ret:
                        frame = gpu_frame.download()
                    else:
                        break
                else:
                    ret, frame = cap.read()
                    if not ret:
                        break

                dx, dy = self.detector.process_frame(frame)
                buffer_data.append((frame_idx, dx, dy))

                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(qimg)

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (time.time() - start_time + 1e-5)
                self.signals.progress.emit(progress, fps)
                frame_idx += 1

            if not use_gpu_decode:
                cap.release()

            if buffer_data:
                append_motion_data(self.video_path, buffer_data)

            self.signals.progress.emit(100, fps)
            self.signals.finished.emit((self.video_path, None))
        except Exception as e:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
