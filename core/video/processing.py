import os
import cv2
import time
import concurrent.futures
from PySide6.QtCore import QRunnable, QObject, Signal
from PySide6.QtGui import QImage
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data

class WorkerSignals(QObject):
    # Sinyal progress: (video_path, progress, fps)
    progress = Signal(str, int, float)
    # Sinyal finished: (video_path, None)
    finished = Signal(object)
    # Sinyal frameReady: (video_path, QImage)
    frameReady = Signal(str, QImage)

def get_next_frame_with_timeout(gpu_reader, timeout=2.0):
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(gpu_reader.nextFrame)
        try:
            ret, gpu_frame = future.result(timeout=timeout)
            return ret, gpu_frame
        except concurrent.futures.TimeoutError:
            logger.warning("Timeout reached while waiting for next frame.")
            return False, None

class VideoProcessingWorker(QRunnable):
    def __init__(self, video_path: str, worker_index: int, metadata: dict, 
                 live_thumbnail=True, live_interval=5.0, use_old_json: bool = False) -> None:
        """
        Parameter use_old_json: Jika True, gunakan file JSON lama (jika ada), 
        jika False, hapus file JSON lama sebelum memulai proses.
        """
        super().__init__()
        self.video_path = video_path
        self.worker_index = worker_index
        self.metadata = metadata
        self.live_thumbnail = live_thumbnail
        self.live_interval = live_interval
        self.use_old_json = use_old_json
        self.stop_flag = False
        self.signals = WorkerSignals()
        self.detector = MotionDetector()
        self.last_live_update = 0
        logger.debug(f"VideoProcessingWorker initialized for video: {video_path}")

    def run(self) -> None:
        logger.info(f"Starting processing for video: {self.video_path}")
        try:
            # Jika tidak menggunakan file JSON lama, hapus file JSON yang sudah ada
            if not self.use_old_json:
                base, _ = os.path.splitext(self.video_path)
                json_file = base + "_motion.json"
                if os.path.exists(json_file):
                    try:
                        os.remove(json_file)
                        logger.debug(f"Old JSON file {json_file} removed.")
                    except Exception:
                        logger.exception(f"Failed to remove old JSON file: {json_file}")

            gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
            logger.info("GPU decoding enabled.")
            cap_meta = cv2.VideoCapture(self.video_path)
            total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
            cap_meta.release()
            if total_frames <= 0:
                total_frames = 1
                logger.debug("Total frames set to 1 due to non-positive metadata.")

            frame_idx = 0
            ret, gpu_frame = get_next_frame_with_timeout(gpu_reader)
            if not ret:
                logger.error("Failed to read first frame with GPU decoding (timeout or error).")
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

            while not self.stop_flag:
                ret, gpu_frame = get_next_frame_with_timeout(gpu_reader)
                if not ret or self.stop_flag:
                    logger.info(f"Stop flag detected or no frame returned. Exiting loop for {self.video_path}.")
                    break

                frame = gpu_frame.download()
                if self.stop_flag:
                    logger.info(f"Stop flag detected after downloading frame. Exiting loop for {self.video_path}.")
                    break

                dx, dy = self.detector.process_frame(frame, frame_index=frame_idx)
                buffer_data.append((frame_idx, dx, dy))

                current_time = time.time()
                if self.live_thumbnail and (current_time - self.last_live_update >= self.live_interval):
                    qimg = convert_frame_to_qimage(frame)
                    self.signals.frameReady.emit(self.video_path, qimg)
                    self.last_live_update = current_time
                    # logger.debug(f"Live thumbnail updated at frame {frame_idx}.")

                processed_frames += 1
                progress = int((frame_idx / total_frames) * 100)
                fps = processed_frames / (current_time - start_time + 1e-5)
                self.signals.progress.emit(self.video_path, progress, fps)
                # logger.debug(f"Frame {frame_idx}: progress {progress}% at {fps:.2f} fps.")
                frame_idx += 1

            if self.live_thumbnail and not self.stop_flag:
                qimg = convert_frame_to_qimage(frame)
                self.signals.frameReady.emit(self.video_path, qimg)
                logger.debug("Final live thumbnail emitted.")

            # Hanya simpan file JSON jika proses tidak dihentikan secara manual
            if not self.stop_flag:
                append_motion_data(self.video_path, buffer_data, self.metadata)
                self.signals.progress.emit(self.video_path, 100, fps)
                self.signals.finished.emit((self.video_path, None))
                logger.info(f"Processing finished for video: {self.video_path}")
            else:
                logger.info(f"Processing for {self.video_path} stopped manually. JSON file not saved.")

        except Exception:
            logger.exception(f"Exception in processing video: {self.video_path}")
        finally:
            logger.info(f"Finished processing for video: {self.video_path}")

    def stop(self):
        self.stop_flag = True
