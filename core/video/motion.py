import torch
import numpy as np
from core.logger import logger
from typing import Tuple

def to_grayscale(frame: np.ndarray) -> torch.Tensor:
    """
    Konversi frame BGR (numpy array) ke tensor grayscale.
    Menggunakan rumus: Gray = 0.114 * B + 0.587 * G + 0.299 * R
    """
    # Ubah frame ke tensor float (shape: H x W x 3)
    tensor = torch.from_numpy(frame).float()
    # Hitung nilai grayscale: karena format BGR, indeks 0 = Blue, 1 = Green, 2 = Red
    grayscale = tensor[..., 0] * 0.114 + tensor[..., 1] * 0.587 + tensor[..., 2] * 0.299
    return grayscale

class MotionDetector:
    """
    MotionDetector yang sepenuhnya menggunakan PyTorch dengan metode phase correlation.
    Semua operasi (konversi, FFT, inverse FFT) dilakukan di PyTorch sehingga dapat
    dipercepat dengan GPU (jika tersedia).
    """
    def __init__(self, device=None) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if device is None else device
        logger.info(f"MotionDetector using device: {self.device}")
        self.prev_frame_tensor = None

    def initialize(self, frame: np.ndarray) -> None:
        # Konversi frame awal ke grayscale dan pindahkan ke device
        gray_tensor = to_grayscale(frame).to(self.device)
        self.prev_frame_tensor = gray_tensor

    def process_frame(self, frame: np.ndarray) -> Tuple[float, float]:
        # Konversi frame saat ini ke grayscale dan pindahkan ke device
        curr_tensor = to_grayscale(frame).to(self.device)
        # Hitung FFT untuk frame sebelumnya dan frame saat ini
        fft_prev = torch.fft.fft2(self.prev_frame_tensor)
        fft_curr = torch.fft.fft2(curr_tensor)
        # Hitung cross-power spectrum dan normalisasi (menghindari pembagian nol dengan epsilon)
        R = fft_prev * torch.conj(fft_curr)
        R = R / (torch.abs(R) + 1e-8)
        # Hitung inverse FFT untuk mendapatkan peta korelasi
        r = torch.fft.ifft2(R)
        r_abs = torch.abs(r)
        # Temukan indeks maksimum pada peta korelasi
        max_idx = torch.argmax(r_abs)
        H, W = r_abs.shape
        peak_y = int(max_idx // W)
        peak_x = int(max_idx % W)
        # Hitung pergeseran dengan penyesuaian wrap-around
        dx = peak_x - W if peak_x > W // 2 else peak_x
        dy = peak_y - H if peak_y > H // 2 else peak_y
        # Perbarui frame sebelumnya untuk iterasi berikutnya
        self.prev_frame_tensor = curr_tensor.clone()
        return float(dx), float(dy)
