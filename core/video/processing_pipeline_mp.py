import cv2
import time
import threading
import queue
from PySide6.QtGui import QImage
from PySide6.QtCore import QBuffer, QIODevice
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage
from utils.motion_file_manager import append_motion_data
from multiprocessing import Queue

# Antrean lokal untuk thread dalam proses
_local_decode_queue = queue.Queue(maxsize=10)
_local_process_queue = queue.Queue(maxsize=10)


def qimage_to_bytes(qimg: QImage) -> bytes:
    """Encode QImage ke PNG bytes."""
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    qimg.save(buf, "PNG")
    return bytes(buf.data())


class DecodingThread(threading.Thread):
    def __init__(self, video_path):
        super().__init__()
        self.video_path = video_path
        self.stop_flag = False

    def run(self):
        try:
            gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
            logger.info("MP Pipeline: GPU decoding diaktifkan.")
            while not self.stop_flag:
                ret, gpu_frame = gpu_reader.nextFrame()
                if not ret:
                    _local_decode_queue.put(None)
                    break
                _local_decode_queue.put(gpu_frame)
        except Exception as e:
            logger.exception(
                f"MP Pipeline: Error di decoding thread untuk {self.video_path}"
            )

    def stop(self):
        self.stop_flag = True
        _local_decode_queue.put(None)


class ProcessingThread(threading.Thread):
    def __init__(self):
        super().__init__()
        self.detector = MotionDetector()
        self.initialized = False
        self.stop_flag = False

    def run(self):
        frame_index = 0
        while not self.stop_flag:
            gpu_frame = _local_decode_queue.get()
            if gpu_frame is None:
                _local_process_queue.put(None)
                break
            frame = gpu_frame.download()
            if not self.initialized:
                self.detector.initialize(frame, frame_index=frame_index)
                self.initialized = True
            else:
                dx, dy = self.detector.process_frame(frame, frame_index=frame_index)
                _local_process_queue.put((frame, dx, dy, frame_index))
            frame_index += 1
            _local_decode_queue.task_done()

    def stop(self):
        self.stop_flag = True
        _local_decode_queue.put(None)


class DisplayThread(threading.Thread):
    def __init__(self, live_thumbnail, video_path, total_frames, progress_queue):
        super().__init__()
        self.live_thumbnail = live_thumbnail
        self.video_path = video_path
        self.total_frames = total_frames
        self.progress_queue = (
            progress_queue  # multiprocessing.Queue untuk update ke proses utama
        )
        self.last_live_update = 0  # Waktu update live view terakhir
        self.start_time = time.time()
        self.processed_frames = 0
        self.stop_flag = False

    def run(self):
        frame_index = 0
        buffer_data = []
        update_interval = 5.0  # Live view update tiap 5 detik
        while not self.stop_flag:
            item = _local_process_queue.get()
            if item is None:
                break
            frame, dx, dy, idx = item
            buffer_data.append((idx, dx, dy))
            self.processed_frames += 1
            progress = int((frame_index / self.total_frames) * 100)
            fps = self.processed_frames / (time.time() - self.start_time + 1e-5)
            self.progress_queue.put(
                {
                    "video_path": self.video_path,
                    "img_bytes": None,
                    "progress": progress,
                    "fps": fps,
                }
            )
            frame_index += 1

            # Update live thumbnail hanya setiap 5 detik
            current_time = time.time()
            if self.live_thumbnail and (
                current_time - self.last_live_update >= update_interval
            ):
                gpu_frame = cv2.cuda_GpuMat()
                gpu_frame.upload(frame)
                frame_cpu = gpu_frame.download()
                qimg = convert_frame_to_qimage(frame_cpu)
                img_bytes = qimage_to_bytes(qimg)
                self.progress_queue.put(
                    {
                        "video_path": self.video_path,
                        "img_bytes": img_bytes,
                        "progress": None,
                        "fps": None,
                    }
                )
                self.last_live_update = current_time

            _local_process_queue.task_done()

        # Update live thumbnail terakhir
        if self.live_thumbnail:
            gpu_frame = cv2.cuda_GpuMat()
            gpu_frame.upload(frame)
            frame_cpu = gpu_frame.download()
            qimg = convert_frame_to_qimage(frame_cpu)
            img_bytes = qimage_to_bytes(qimg)
            self.progress_queue.put(
                {
                    "video_path": self.video_path,
                    "img_bytes": img_bytes,
                    "progress": None,
                    "fps": None,
                }
            )
        append_motion_data(self.video_path, buffer_data)
        self.progress_queue.put(
            {
                "video_path": self.video_path,
                "finished": True,
                "motion_data": buffer_data,
            }
        )

    def stop(self):
        self.stop_flag = True
        _local_process_queue.put(None)


def run_pipeline_process(video_path, live_thumbnail, progress_queue):
    cap_meta = cv2.VideoCapture(video_path)
    total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
    cap_meta.release()
    if total_frames <= 0:
        total_frames = 1

    decoding_thread = DecodingThread(video_path)
    processing_thread = ProcessingThread()
    display_thread = DisplayThread(
        live_thumbnail, video_path, total_frames, progress_queue
    )

    decoding_thread.start()
    processing_thread.start()
    display_thread.start()

    decoding_thread.join()
    processing_thread.join()
    display_thread.join()
