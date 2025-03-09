import cv2
import cupy as cp
from core.logger import logger

GPU_USED_ONCE = False
CPU_USED_ONCE = False

def to_grayscale_cuda(frame) -> cp.ndarray:
    """
    Mengupload frame (BGR atau BGRA) ke GPU, mengonversinya ke grayscale menggunakan cv2.cuda,
    lalu mengembalikan hasilnya sebagai Cupy array (float32).
    Jika frame sudah grayscale, langsung dikonversi ke Cupy array.
    """
    global GPU_USED_ONCE, CPU_USED_ONCE
    try:
        # Jika frame sudah grayscale (1 channel)
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            if not CPU_USED_ONCE:
                logger.debug("Motion: Frame grayscale, gunakan CPU konversi.")
                CPU_USED_ONCE = True
            return cp.asarray(frame.astype('float32'))

        # Tentukan flag konversi yang sesuai
        conversion_flag = cv2.COLOR_BGR2GRAY if frame.shape[2] == 3 else cv2.COLOR_BGRA2GRAY

        # Hanya log sekali saat berhasil pakai GPU
        if not GPU_USED_ONCE:
            logger.debug("Motion: GPU grayscale conversion diaktifkan.")
            GPU_USED_ONCE = True

        gpu_frame = cv2.cuda_GpuMat()
        gpu_frame.upload(frame)
        gpu_gray = cv2.cuda.cvtColor(gpu_frame, conversion_flag)
        gray_np = gpu_gray.download().astype('float32')
        return cp.asarray(gray_np)
    except Exception as e:
        # Fallback ke CPU
        if not CPU_USED_ONCE:
            logger.debug("Motion: Gagal konversi GPU, fallback ke CPU.")
            CPU_USED_ONCE = True

        if len(frame.shape) < 3 or frame.shape[2] == 1:
            gray = frame.astype('float32')
        else:
            conversion_flag = cv2.COLOR_BGR2GRAY if frame.shape[2] == 3 else cv2.COLOR_BGRA2GRAY
            gray = cv2.cvtColor(frame, conversion_flag).astype('float32')
        return cp.asarray(gray)

def phase_correlate_gpu(A: cp.ndarray, B: cp.ndarray, eps=1e-8) -> tuple:
    """
    Menghitung phase correlation antara dua Cupy arrays (A dan B) menggunakan FFT GPU.
    Mengembalikan pergeseran (dx, dy).
    """
    # Di sini kita tidak lagi log setiap langkah, cukup jalankan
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
    MotionDetector yang menggunakan OpenCV CUDA untuk konversi grayscale
    dan Cupy untuk FFT serta phase correlation di GPU.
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
