import torch
import numpy as np
from core.logger import logger
from typing import Tuple

def to_grayscale(frame: np.ndarray, device: torch.device) -> torch.Tensor:
    """
    Konversi frame (BGR) dari numpy array ke grayscale tensor di GPU.
    Menggunakan pinned memory (np.ascontiguousarray) dan transfer non_blocking.
    """
    tensor = torch.from_numpy(frame).to(device, dtype=torch.float32, non_blocking=True)
    grayscale = tensor[..., 0] * 0.114 + tensor[..., 1] * 0.587 + tensor[..., 2] * 0.299
    return grayscale.contiguous()

def to_grayscale_tensor(gpu_tensor: torch.Tensor) -> torch.Tensor:
    """
    Konversi tensor (format BGR) yang sudah berada di GPU ke grayscale.
    """
    grayscale = gpu_tensor[..., 0] * 0.114 + gpu_tensor[..., 1] * 0.587 + gpu_tensor[..., 2] * 0.299
    return grayscale.contiguous()

class MotionDetector:
    """
    MotionDetector berbasis PyTorch yang menggunakan phase correlation.
    Dapat menerima input sebagai numpy array (fallback) atau torch.Tensor yang sudah berada di GPU.
    Optimasi:
      - Pinned memory melalui np.ascontiguousarray
      - Mixed precision dengan torch.amp.autocast
      - CUDA backend benchmark diaktifkan
    """
    def __init__(self, device=None) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if device is None else device
        logger.info(f"MotionDetector using device: {self.device}")
        self.prev_frame_tensor = None
        torch.backends.cudnn.benchmark = True

    def initialize(self, frame) -> None:
        """
        Inisialisasi dengan frame pertama.
        Jika frame sudah berupa torch.Tensor dan berada di GPU, langsung konversi ke grayscale.
        Jika berupa numpy array, gunakan fungsi to_grayscale.
        """
        if isinstance(frame, torch.Tensor) and frame.device == self.device:
            self.prev_frame_tensor = to_grayscale_tensor(frame)
        else:
            frame_pinned = np.ascontiguousarray(frame)
            self.prev_frame_tensor = to_grayscale(frame_pinned, self.device)

    def process_frame(self, frame) -> Tuple[float, float]:
        """
        Proses frame berikutnya untuk menghitung pergeseran (dx, dy) menggunakan phase correlation.
        Input dapat berupa torch.Tensor (data sudah di GPU) atau numpy array.
        """
        if isinstance(frame, torch.Tensor) and frame.device == self.device:
            curr_tensor = to_grayscale_tensor(frame)
        else:
            frame_pinned = np.ascontiguousarray(frame)
            curr_tensor = to_grayscale(frame_pinned, self.device)
        with torch.amp.autocast(device_type='cuda'):
            fft_prev = torch.fft.fft2(self.prev_frame_tensor)
            fft_curr = torch.fft.fft2(curr_tensor)
            R = fft_prev * torch.conj(fft_curr)
            R = R / (torch.abs(R) + 1e-8)
            r = torch.fft.ifft2(R)
            r_abs = torch.abs(r)
        max_idx = torch.argmax(r_abs)
        H, W = r_abs.shape
        peak_y = int(max_idx // W)
        peak_x = int(max_idx % W)
        dx = peak_x - W if peak_x > W // 2 else peak_x
        dy = peak_y - H if peak_y > H // 2 else peak_y
        self.prev_frame_tensor = curr_tensor.clone()
        return float(dx), float(dy)
