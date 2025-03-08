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
from utils.gpu_utils import gpu_mat_to_tensor

class WorkerSignals(QObject):
    progress = Signal(int, float)      # Emit progress (persentase, FPS)
    finished = Signal(object)          # Emit hasil akhir
    frameReady = Signal(QImage)        # Emit QImage untuk preview video

class VideoProcessingWorker(QRunnable):
    """
    Worker untuk memproses video menggunakan MotionDetector berbasis PyTorch.
    Fitur:
      - GPU decoding: jika tersedia, menggunakan cv2.cudacodec.createVideoReader().
      - Mengonversi output GPU decoding langsung ke torch.Tensor menggunakan gpu_mat_to_tensor().
      - Pinned memory, mixed precision, dan CUDA stream digunakan untuk memaksimalkan performa.
      - Fallback ke CPU decoding jika GPU decoding tidak tersedia.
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
            use_gpu_decode = False
            try:
                gpu_reader = cv2.cudacodec.createVideoReader(self.video_path)
                use_gpu_decode = True
                logger.info("Using GPU decoding.")
            except Exception as e:
                logger.warning("GPU decoding not available, falling back to CPU decoding.")
                cap = cv2.VideoCapture(self.video_path)

            # Dapatkan total frame menggunakan metadata
            cap_meta = cv2.VideoCapture(self.video_path)
            total_frames = int(cap_meta.get(cv2.CAP_PROP_FRAME_COUNT))
            cap_meta.release()
            if total_frames <= 0:
                total_frames = 1

            frame_idx = 0
            if use_gpu_decode:
                ret, gpu_frame = gpu_reader.nextFrame()
                if ret:
                    # Konversi GpuMat langsung ke tensor di GPU
                    frame_tensor = gpu_mat_to_tensor(gpu_frame)
                    self.detector.initialize(frame_tensor)
                    # Untuk preview, kita bisa mengonversi tensor ke numpy (jika diperlukan)
                    frame = frame_tensor.cpu().numpy().astype(np.uint8)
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
            cuda_stream = torch.cuda.Stream() if self.device.type == 'cuda' else None

            while ret:
                if self.stop_flag:
                    logger.warning(f"Stop flag received for {self.video_path}.")
                    break

                if use_gpu_decode:
                    ret, gpu_frame = gpu_reader.nextFrame()
                    if ret:
                        # Konversi langsung ke tensor di GPU
                        frame_tensor = gpu_mat_to_tensor(gpu_frame)
                        # Untuk preview, kita konversi ke numpy
                        frame = frame_tensor.cpu().numpy().astype(np.uint8)
                    else:
                        break
                else:
                    ret, frame = cap.read()
                    if not ret:
                        break

                if cuda_stream:
                    with torch.cuda.stream(cuda_stream):
                        if use_gpu_decode:
                            dx, dy = self.detector.process_frame(frame_tensor)
                        else:
                            dx, dy = self.detector.process_frame(frame)
                else:
                    if use_gpu_decode:
                        dx, dy = self.detector.process_frame(frame_tensor)
                    else:
                        dx, dy = self.detector.process_frame(frame)

                # Simpan data motion; di sini buffer_data diset per frame
                buffer_data = [(frame_idx, dx, dy)]
                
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
