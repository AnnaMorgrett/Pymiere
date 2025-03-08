import torch
import numpy as np
from core.logger import logger
from typing import Tuple

def to_grayscale(frame: np.ndarray, device: torch.device) -> torch.Tensor:
    """
    Konversi frame (BGR) dari numpy array ke grayscale tensor di GPU.
    Menggunakan pinned memory (melalui np.ascontiguousarray) dan transfer non_blocking.
    """
    tensor = torch.from_numpy(frame).to(device, dtype=torch.float32, non_blocking=True)
    grayscale = tensor[..., 0] * 0.114 + tensor[..., 1] * 0.587 + tensor[..., 2] * 0.299
    return grayscale.contiguous()

class MotionDetector:
    """
    MotionDetector dengan PyTorch yang menggunakan phase correlation.
    Dioptimalkan untuk pemrosesan GPU dengan:
      - Pinned memory (np.ascontiguousarray)
      - Mixed precision (torch.amp.autocast)
      - CUDA backend benchmark diaktifkan (torch.backends.cudnn.benchmark = True)
    """
    def __init__(self, device=None) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if device is None else device
        logger.info(f"MotionDetector using device: {self.device}")
        self.prev_frame_tensor = None
        torch.backends.cudnn.benchmark = True  # Optimasi untuk ukuran gambar tetap

    def initialize(self, frame: np.ndarray) -> None:
        # Pastikan frame dalam memory pinned
        frame_pinned = np.ascontiguousarray(frame)
        self.prev_frame_tensor = to_grayscale(frame_pinned, self.device)

    def process_frame(self, frame: np.ndarray) -> Tuple[float, float]:
        # Pastikan frame dalam memory pinned
        frame_pinned = np.ascontiguousarray(frame)
        curr_tensor = to_grayscale(frame_pinned, self.device)
        
        # Gunakan mixed precision untuk mengurangi beban komputasi
        with torch.amp.autocast(device_type='cuda'):
            fft_prev = torch.fft.fft2(self.prev_frame_tensor)
            fft_curr = torch.fft.fft2(curr_tensor)
            R = fft_prev * torch.conj(fft_curr)
            R = R / (torch.abs(R) + 1e-8)
            r = torch.fft.ifft2(R)
            r_abs = torch.abs(r)
        
        # Temukan indeks puncak pada peta korelasi
        max_idx = torch.argmax(r_abs)
        H, W = r_abs.shape
        peak_y = int(max_idx // W)
        peak_x = int(max_idx % W)
        dx = peak_x - W if peak_x > W // 2 else peak_x
        dy = peak_y - H if peak_y > H // 2 else peak_y

        self.prev_frame_tensor = curr_tensor.clone()
        return float(dx), float(dy)
