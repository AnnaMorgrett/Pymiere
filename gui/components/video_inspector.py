import cv2
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap, QImage
from core.logger import logger
from utils.motion_file_manager import load_motion_data

def frame_to_qpixmap(frame_bgr):
    """Convert BGR (OpenCV) frame to QPixmap."""
    height, width, channels = frame_bgr.shape
    # Ubah BGR jadi RGB
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    # Buat QImage
    qimg = QImage(rgb.data, width, height, 3 * width, QImage.Format_RGB888)
    return QPixmap.fromImage(qimg)

class VideoInspector(QWidget):
    def __init__(self, live_thumbnail=False, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Video Inspector (OpenCV)")

        self.capture = None
        self.timer = None
        self.isPlaying = False
        self.raw_data = {}
        self.threshold_value = 10

        layout = QVBoxLayout(self)

        # Tombol play/stop
        btn_layout = QHBoxLayout()
        self.playButton = QPushButton("Play")
        self.playButton.clicked.connect(self.playPause)
        btn_layout.addWidget(self.playButton)

        self.stopButton = QPushButton("Stop")
        self.stopButton.clicked.connect(self.stopVideo)
        btn_layout.addWidget(self.stopButton)
        layout.addLayout(btn_layout)

        # Label untuk menampilkan frame video
        self.videoLabel = QLabel()
        self.videoLabel.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.videoLabel)

        # Label info motion
        self.motionLabel = QLabel("Motion data: Not loaded.")
        layout.addWidget(self.motionLabel)

        self.setLayout(layout)

    def loadVideoFile(self, video_path: str, raw_data_list=None, metadata=None):
        logger.debug(f"Loading video via OpenCV: {video_path}")
        # Bersihkan capture dan timer jika sebelumnya sedang jalan
        self.stopVideo()

        # Muat data motion
        loaded_data = load_motion_data(video_path)
        if loaded_data:
            self.raw_data = loaded_data
        else:
            if raw_data_list:
                self.raw_data = {f: (dx, dy) for (f, dx, dy) in raw_data_list}
            else:
                self.raw_data = {}

        # Buka video dengan OpenCV
        self.capture = cv2.VideoCapture(video_path)
        if not self.capture.isOpened():
            logger.warning(f"OpenCV failed to open {video_path}")

        # Tampilkan contoh data motion (jika ada)
        if self.raw_data:
            sample_key = next(iter(self.raw_data))
            dx, dy = self.raw_data[sample_key]
            self.motionLabel.setText(f"Sample motion at frame {sample_key}: dx={dx:.2f}, dy={dy:.2f}")
        else:
            self.motionLabel.setText("No motion data available.")

        # (Opsional) Tampilkan satu frame awal
        ret, frame = self.capture.read()
        if ret:
            pixmap = frame_to_qpixmap(frame)
            self.videoLabel.setPixmap(pixmap)
        # Reset posisi capture ke awal
        self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)

        # Info metadata
        info_text = f"Loaded video: {video_path}"
        if metadata:
            w = metadata.get('width', '?')
            h = metadata.get('height', '?')
            fr = metadata.get('frame_rate', '?')
            info_text += f"\nResolution: {w}x{h}, Frame rate: {fr}"
        logger.debug(info_text)

    def playPause(self):
        """Play/Pause video dengan OpenCV + QTimer."""
        if not self.capture:
            return
        if self.isPlaying:
            # Pause
            if self.timer:
                self.timer.stop()
            self.isPlaying = False
            self.playButton.setText("Play")
        else:
            # Play
            if not self.timer:
                self.timer = QTimer(self)
                self.timer.timeout.connect(self.updateFrame)
            self.timer.start(40)  # ~25 fps
            self.isPlaying = True
            self.playButton.setText("Pause")

    def stopVideo(self):
        """Stop video: hentikan timer, lepaskan capture, dan hapus frame dari label."""
        if self.timer:
            self.timer.stop()
        self.isPlaying = False
        if self.capture:
            self.capture.release()
            self.capture = None
        self.playButton.setText("Play")
        self.videoLabel.clear()

    def updateFrame(self):
        """Callback timer untuk membaca frame berikutnya dan menampilkannya."""
        if not self.capture:
            return
        ret, frame = self.capture.read()
        if not ret:
            # Video habis atau error => stop
            self.stopVideo()
            return
        pixmap = frame_to_qpixmap(frame)
        self.videoLabel.setPixmap(pixmap)

    def setThreshold(self, value: int) -> None:
        self.threshold_value = value
