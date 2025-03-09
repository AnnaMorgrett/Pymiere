import cv2
import cupy as cp
from core.logger import logger

def to_grayscale_cuda(frame) -> cp.ndarray:
    """
    Mengupload frame (BGR atau BGRA) ke GPU, mengonversinya ke grayscale menggunakan cv2.cuda,
    lalu mengembalikan hasilnya sebagai Cupy array (float32).
    Jika frame sudah grayscale, langsung dikonversi ke Cupy array.
    """
    try:
        # Jika frame sudah grayscale (1 channel)
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            logger.debug("Frame sudah grayscale; menggunakan CPU untuk konversi dan mengubah ke Cupy array.")
            return cp.asarray(frame.astype('float32'))
        # Tentukan flag konversi yang sesuai
        conversion_flag = cv2.COLOR_BGR2GRAY if frame.shape[2] == 3 else cv2.COLOR_BGRA2GRAY
        logger.debug("Mengupload frame ke GPU untuk konversi grayscale.")
        gpu_frame = cv2.cuda_GpuMat()
        gpu_frame.upload(frame)
        logger.debug("Menggunakan GPU untuk konversi grayscale.")
        gpu_gray = cv2.cuda.cvtColor(gpu_frame, conversion_flag)
        gray_np = gpu_gray.download().astype('float32')
        logger.debug("Frame berhasil dikonversi dengan GPU; mengubah hasil ke Cupy array.")
        gray_cp = cp.asarray(gray_np)
        return gray_cp
    except Exception as e:
        logger.warning("Konversi grayscale dengan GPU gagal, fallback ke CPU.", exc_info=e)
        # Fallback ke CPU
        if len(frame.shape) < 3 or frame.shape[2] == 1:
            logger.debug("Fallback: Frame sudah grayscale, gunakan CPU.")
            gray = frame.astype('float32')
        else:
            conversion_flag = cv2.COLOR_BGR2GRAY if frame.shape[2] == 3 else cv2.COLOR_BGRA2GRAY
            logger.debug("Fallback: Menggunakan CPU untuk konversi grayscale.")
            gray = cv2.cvtColor(frame, conversion_flag).astype('float32')
        return cp.asarray(gray)

def phase_correlate_gpu(A: cp.ndarray, B: cp.ndarray, eps=1e-8) -> tuple:
    """
    Menghitung phase correlation antara dua Cupy arrays (A dan B) menggunakan FFT GPU.
    Mengembalikan pergeseran (dx, dy).
    """
    logger.debug("Melakukan FFT pada frame sebelumnya menggunakan Cupy.")
    F1 = cp.fft.fft2(A)
    logger.debug("Melakukan FFT pada frame saat ini menggunakan Cupy.")
    F2 = cp.fft.fft2(B)
    logger.debug("Menghitung cross-power spectrum pada GPU.")
    R = F1 * cp.conj(F2)
    R /= cp.abs(R) + eps
    logger.debug("Melakukan inverse FFT pada cross-power spectrum.")
    r = cp.fft.ifft2(R)
    r_abs = cp.abs(r)
    max_idx = cp.argmax(r_abs)
    H, W = r_abs.shape
    peak_y = int(max_idx // W)
    peak_x = int(max_idx % W)
    dx = peak_x - W if peak_x > W // 2 else peak_x
    dy = peak_y - H if peak_y > H // 2 else peak_y
    logger.debug(f"Phase correlation GPU menghasilkan pergeseran: (dx: {dx}, dy: {dy}).")
    return dx, dy

class MotionDetector:
    """
    MotionDetector yang menggunakan OpenCV CUDA untuk konversi grayscale
    dan Cupy untuk FFT serta phase correlation di GPU.
    """
    def __init__(self) -> None:
        self.prev_gray = None

    def initialize(self, frame) -> None:
        logger.debug("Inisialisasi MotionDetector dengan frame pertama.")
        self.prev_gray = to_grayscale_cuda(frame)

    def process_frame(self, frame) -> tuple:
        logger.debug("Memproses frame berikutnya untuk mendeteksi motion menggunakan GPU.")
        current_gray = to_grayscale_cuda(frame)
        dx, dy = phase_correlate_gpu(self.prev_gray, current_gray)
        self.prev_gray = current_gray  # Tetap simpan di GPU
        logger.debug(f"Motion detected: dx = {dx}, dy = {dy}")
        return float(dx), float(dy)
