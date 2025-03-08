import cupy as cp
import torch

def gpu_mat_to_tensor(gpu_mat) -> torch.Tensor:
    """
    Konversi cv2.cuda_GpuMat ke torch.Tensor secara langsung di GPU.
    Fungsi ini menggunakan cupy untuk mendapatkan array dari GpuMat, lalu mengonversinya ke torch.Tensor
    melalui DLPack.
    
    Pastikan cupy terinstall dan cv2.cuda_GpuMat mendukung konversi ini.
    """
    cupy_array = cp.asarray(gpu_mat)
    tensor = torch.utils.dlpack.from_dlpack(cupy_array.toDlpack())
    return tensor
