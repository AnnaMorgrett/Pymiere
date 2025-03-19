import cv2
import time
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data


class WorkerSignals(QObject):
    # Sinyal progress sekarang membawa video_path, progress percentage, dan fps.
    progress = Signal(str, int, float)  # (video_path, progress, fps)
    finished = Signal(object)  # (video_path, None)
    # Sinyal frameReady membawa video_path dan QImage (untuk live thumbnail)
    frameReady = Signal(str, QImage)


class VideoProcessingWorker(QRunnable):
    def __init__(
        self,
        video_path: str,
        worker_index: int,
        metadata: dict,
        live_thumbnail=True,
        live_interval=5.0,
    ) -> None:
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.metadata = metadata  # Metadata video (frame count, frame rate, dsb.)
        self.live_thumbnail = live_thumbnail
        self.live_interval = live_interval
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.detector = MotionDetector()
        self.last_live_update = 0
        logger.debug(f"VideoProcessingWorker initialized for video: {video_path}")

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
                logger.debug("Total frames set to 1 due to non-positive metadata.")

            frame_idx = 0
            ret, gpu_frame = gpu_reader.nextFrame()
            if not ret:
                logger.error("Failed to read first frame with GPU decoding.")
                return

            frame = gpu_frame.download()
            self.detector.initialize(frame, frame_index=frame_idx)
            current_time = time.time()
            self.last_live_update = current_time
            if self.live_thumbnail:
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(self.video_path, qimg)
                logger.debug("Live thumbnail emitted for first frame.")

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
                    self.signals.frameReady.emit(self.video_path, qimg)
                    self.last_live_update = current_time
                    logger.debug(f"Live thumbnail updated at frame {frame_idx}.")

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (current_time - start_time + 1e-5)
                self.signals.progress.emit(self.video_path, progress, fps)
                logger.debug(
                    f"Frame {frame_idx}: progress {progress}% at {fps:.2f} fps."
                )
                frame_idx += 1

            if self.live_thumbnail:
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(self.video_path, qimg)
                logger.debug("Final live thumbnail emitted.")

            append_motion_data(self.video_path, buffer_data, self.metadata)
            self.signals.progress.emit(self.video_path, 100, fps)
            self.signals.finished.emit((self.video_path, None))
            logger.info(f"Processing finished for video: {self.video_path}")
        except Exception:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")
