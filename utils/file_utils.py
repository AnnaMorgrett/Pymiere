import cv2
from PySide6.QtGui import QImage, QPixmap

def generate_thumbnail(filepath: str, thumb_width=120, thumb_height=68, last_frame=False) -> QPixmap:
    cap = cv2.VideoCapture(filepath)
    if not cap.isOpened():
        return QPixmap()
    if last_frame:
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames - 1)
    ret, frame = cap.read()
    cap.release()
    if ret and frame is not None:
        # Coba gunakan OpenCV CUDA untuk resize
        try:
            gpu_frame = cv2.cuda_GpuMat()
            gpu_frame.upload(frame)
            gpu_resized = cv2.cuda.resize(gpu_frame, (thumb_width, thumb_height))
            frame = gpu_resized.download()
        except Exception as e:
            frame = cv2.resize(frame, (thumb_width, thumb_height), interpolation=cv2.INTER_AREA)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qimage = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qimage)
    return QPixmap()

def frames_to_hhmmss(frame_count: int, frame_rate: float) -> str:
    total_seconds = int(frame_count / frame_rate) if frame_rate > 0 else 0
    hours = total_seconds // 3600
    mins = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02}:{mins:02}:{secs:02}"

def convert_frame_to_qimage(frame) -> QImage:
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb_frame.shape
    bytes_per_line = ch * w
    return QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
