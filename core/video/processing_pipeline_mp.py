import cv2
import time
import threading
import queue
from core.logger import logger
from core.video.motion import MotionDetector
from utils.file_utils import convert_frame_to_qimage, qimage_to_bytes
from utils.motion_file_manager import append_motion_data

# Dua queue global untuk pipeline
_local_decode_queue = queue.Queue(maxsize=10)
_local_process_queue = queue.Queue(maxsize=10)

def clear_queue(q):
    while not q.empty():
        try:
            q.get_nowait()
            q.task_done()
        except queue.Empty:
            break

class DecodingThread(threading.Thread):
    def __init__(self, video_path):
        super().__init__()
        self.video_path = video_path
        self.stop_flag = False
        logger.info(f"MP Pipeline: DecodingThread initialized for {video_path}")

    def run(self):
        try:
            gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
            logger.info("MP Pipeline: GPU decoding enabled.")
            while not self.stop_flag:
                ret, gpu_frame = gpu_reader.nextFrame()
                if not ret:
                    _local_decode_queue.put(None)
                    break
                _local_decode_queue.put(gpu_frame)
        except Exception:
            logger.exception(f"MP Pipeline: Error in decoding thread for {self.video_path}")

    def stop(self):
        self.stop_flag = True
        clear_queue(_local_decode_queue)
        _local_decode_queue.put(None)
        logger.info("MP Pipeline: DecodingThread stop signal issued.")

class ProcessingThread(threading.Thread):
    def __init__(self):
        super().__init__()
        self.detector = MotionDetector()
        self.initialized = False
        self.stop_flag = False
        logger.info("MP Pipeline: ProcessingThread initialized.")

    def run(self):
        frame_index = 0
        while not self.stop_flag:
            try:
                gpu_frame = _local_decode_queue.get(timeout=1)
            except queue.Empty:
                continue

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
        logger.info("MP Pipeline: ProcessingThread finished.")

    def stop(self):
        self.stop_flag = True
        clear_queue(_local_decode_queue)
        clear_queue(_local_process_queue)
        _local_decode_queue.put(None)
        _local_process_queue.put(None)
        logger.info("MP Pipeline: ProcessingThread stop signal issued.")

class DisplayThread(threading.Thread):
    def __init__(self, live_thumbnail, video_path, total_frames, progress_queue, metadata=None):
        super().__init__()
        self.live_thumbnail = live_thumbnail
        self.video_path = video_path
        self.total_frames = total_frames
        self.progress_queue = progress_queue
        self.last_live_update = 0
        self.start_time = time.time()
        self.processed_frames = 0
        self.stop_flag = False
        self.metadata = metadata or {}
        self.buffer_data = []
        logger.info(f"MP Pipeline: DisplayThread initialized for {video_path}")

    def run(self):
        frame_index = 0
        update_interval = 5.0
        while not self.stop_flag:
            try:
                item = _local_process_queue.get(timeout=1)
            except queue.Empty:
                continue

            if item is None:
                break

            frame, dx, dy, idx = item
            self.buffer_data.append((idx, dx, dy))
            self.processed_frames += 1
            progress = int((frame_index / self.total_frames) * 100)
            fps = self.processed_frames / (time.time() - self.start_time + 1e-5)
            self.progress_queue.put({
                "video_path": self.video_path,
                "img_bytes": None,
                "progress": progress,
                "fps": fps,
            })
            frame_index += 1

            current_time = time.time()
            if self.live_thumbnail and (current_time - self.last_live_update >= update_interval):
                gpu_frame = cv2.cuda_GpuMat()
                gpu_frame.upload(frame)
                frame_cpu = gpu_frame.download()
                qimg = convert_frame_to_qimage(frame_cpu)
                img_bytes = qimage_to_bytes(qimg)
                self.progress_queue.put({
                    "video_path": self.video_path,
                    "img_bytes": img_bytes,
                    "progress": None,
                    "fps": None,
                })
                self.last_live_update = current_time

            _local_process_queue.task_done()

        if self.live_thumbnail and frame is not None:
            gpu_frame = cv2.cuda_GpuMat()
            gpu_frame.upload(frame)
            frame_cpu = gpu_frame.download()
            qimg = convert_frame_to_qimage(frame_cpu)
            img_bytes = qimage_to_bytes(qimg)
            self.progress_queue.put({
                "video_path": self.video_path,
                "img_bytes": img_bytes,
                "progress": None,
                "fps": None,
            })

        append_motion_data(self.video_path, self.buffer_data, self.metadata)
        self.progress_queue.put({
            "video_path": self.video_path,
            "finished": True,
            "motion_data": self.buffer_data,
        })
        logger.info(f"MP Pipeline: DisplayThread finished for {self.video_path}.")

    def stop(self):
        self.stop_flag = True
        clear_queue(_local_process_queue)
        _local_process_queue.put(None)
        logger.info("MP Pipeline: DisplayThread stop signal issued.")

def run_pipeline_process(video_path, live_thumbnail, progress_queue, metadata=None):
    cap_meta = cv2.VideoCapture(video_path)
    total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
    cap_meta.release()
    if total_frames <= 0:
        total_frames = 1

    decoding_thread = DecodingThread(video_path)
    processing_thread = ProcessingThread()
    display_thread = DisplayThread(live_thumbnail, video_path, total_frames, progress_queue, metadata)

    logger.info("MP Pipeline: Starting pipeline threads.")
    decoding_thread.start()
    processing_thread.start()
    display_thread.start()

    decoding_thread.join()
    processing_thread.join()
    display_thread.join()
    logger.info(f"MP Pipeline: Finished pipeline for video {video_path}.")
