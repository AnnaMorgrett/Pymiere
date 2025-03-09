import cv2
import numpy as np
import cupy as cp
from core.logger import logger

def to_grayscale_cuda(frame: np.ndarray) -> cp.ndarray:
    """
    Mengupload frame (BGR atau BGRA) ke GPU, mengonversinya ke grayscale menggunakan cv2.cuda,
    lalu mengembalikan hasilnya sebagai array Cupy (float32).
    Jika frame sudah grayscale, langsung dikonversi ke Cupy array.
    """
    try:
        # Jika frame sudah grayscale (1 channel)
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            return cp.asarray(frame.astype('float32'))
        # Jika frame memiliki 4 channel (misalnya BGRA)
        elif frame.shape[2] == 4:
            conversion_flag = cv2.COLOR_BGRA2GRAY
        else:
            conversion_flag = cv2.COLOR_BGR2GRAY

        gpu_frame = cv2.cuda_GpuMat()
        gpu_frame.upload(frame)
        gpu_gray = cv2.cuda.cvtColor(gpu_frame, conversion_flag)
        gray_np = gpu_gray.download().astype('float32')
        gray_cp = cp.asarray(gray_np)
        return gray_cp
    except Exception as e:
        logger.warning("CUDA grayscale conversion failed, falling back to CPU.", exc_info=e)
        # Fallback ke CPU, kemudian konversi ke Cupy array
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            gray = frame.astype('float32')
        elif frame.shape[2] == 4:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY).astype('float32')
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype('float32')
        return cp.asarray(gray)

def phase_correlate_gpu(A: cp.ndarray, B: cp.ndarray, eps=1e-8) -> tuple:
    """
    Menghitung phase correlation antara dua gambar (A dan B) yang merupakan Cupy arrays.
    Mengembalikan pergeseran (dx, dy) sebagai tuple.
    """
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
    """
    MotionDetector berbasis OpenCV dan Cupy yang menggunakan phase correlation di GPU.
    Frame pertama dikonversi ke grayscale menggunakan CUDA, dan setiap frame berikutnya
    diproses dengan phase correlation GPU untuk menghitung pergeseran (dx, dy).
    """
    def __init__(self) -> None:
        self.prev_gray = None

    def initialize(self, frame) -> None:
        self.prev_gray = to_grayscale_cuda(frame)

    def process_frame(self, frame) -> tuple:
        current_gray = to_grayscale_cuda(frame)
        dx, dy = phase_correlate_gpu(self.prev_gray, current_gray)
        self.prev_gray = current_gray
        return float(dx), float(dy)
