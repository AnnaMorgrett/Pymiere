# core/video/motion.py

import cv2
import cupy as cp
from core.logger import logger
from config import GPU_CACHE_MAX_BYTES  # Impor batas cache dari config
from utils.gpu_frame_cache import GPUFrameCache

# Gunakan GPU_CACHE_MAX_BYTES dari config
frame_cache = GPUFrameCache(max_bytes=GPU_CACHE_MAX_BYTES)

GPU_USED_ONCE = False
CPU_USED_ONCE = False


def to_grayscale_cuda(frame, cache_key=None) -> cp.ndarray:
    global GPU_USED_ONCE, CPU_USED_ONCE
    if cache_key is not None:
        cached = frame_cache.get_frame(cache_key)
        if cached is not None:
            return cached
    try:
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            if not CPU_USED_ONCE:
                logger.debug(
                    "Motion: CPU digunakan untuk frame grayscale (pertama kali)."
                )
                CPU_USED_ONCE = True
            result = cp.asarray(frame.astype("float32"))
        else:
            conversion_flag = (
                cv2.COLOR_BGRA2GRAY if frame.shape[2] == 4 else cv2.COLOR_BGR2GRAY
            )
            if not GPU_USED_ONCE:
                logger.debug(
                    "Motion: GPU digunakan untuk konversi grayscale (pertama kali)."
                )
                GPU_USED_ONCE = True
            gpu_frame = cv2.cuda_GpuMat()
            gpu_frame.upload(frame)
            gpu_gray = cv2.cuda.cvtColor(gpu_frame, conversion_flag)
            gray_np = gpu_gray.download().astype("float32")
            result = cp.asarray(gray_np)
    except Exception as e:
        logger.warning("Motion: GPU grayscale gagal, fallback ke CPU.", exc_info=e)
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            gray = frame.astype("float32")
        else:
            conversion_flag = (
                cv2.COLOR_BGRA2GRAY if frame.shape[2] == 4 else cv2.COLOR_BGR2GRAY
            )
            gray = cv2.cvtColor(frame, conversion_flag).astype("float32")
        result = cp.asarray(gray)
    if cache_key is not None:
        frame_cache.add_frame(cache_key, result)
    return result


def phase_correlate_gpu(A: cp.ndarray, B: cp.ndarray, eps=1e-8) -> tuple:
    F1 = cp.fft.fft2(A)
    F2 = cp.fft.fft2(B)
    R = F1 * cp.conj(F2)
    R /= cp.abs(R) + eps
    r = cp.fft.ifft2(R)
    r_abs = cp.abs(r)
    max_idx = cp.argmax(r_abs)
    H, W = r_abs.shape
    peak_y = int(max_idx // W)
    peak_x = int(max_idx % W)
    dx = peak_x - W if peak_x > W // 2 else peak_x
    dy = peak_y - H if peak_y > H // 2 else peak_y
    return dx, dy


class MotionDetector:
    def __init__(self) -> None:
        self.prev_gray = None

    def initialize(self, frame, frame_index=None) -> None:
        key = f"frame_{frame_index}" if frame_index is not None else None
        logger.debug("MotionDetector: Inisialisasi frame pertama.")
        self.prev_gray = to_grayscale_cuda(frame, cache_key=key)

    def process_frame(self, frame, frame_index=None) -> tuple:
        key = f"frame_{frame_index}" if frame_index is not None else None
        current_gray = to_grayscale_cuda(frame, cache_key=key)
        dx, dy = phase_correlate_gpu(self.prev_gray, current_gray)
        self.prev_gray = current_gray
        return float(dx), float(dy)
