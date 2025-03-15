import os
import sys
import cv2
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QMessageBox
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from core.logger import logger

class OpenCVVideoInspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Video Inspector - OpenCV Player")
        self.resize(1000, 600)
        exe_path = os.path.abspath(sys.executable).replace("\\", "/")
        logger.debug(f"[OpenCV] __init__ in {exe_path}")
        logger.debug(f"[OpenCV] cv2 version: {cv2.__version__}")

        layout = QVBoxLayout(self)
        self.videoLabel = QLabel("OpenCV Player", self)
        self.videoLabel.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.videoLabel)

        controls_layout = QHBoxLayout()
        self.play_button = QPushButton("Play", self)
        self.play_button.clicked.connect(self.playPause)
        controls_layout.addWidget(self.play_button)

        self.stop_button = QPushButton("Stop", self)
        self.stop_button.clicked.connect(self.stopVideo)
        controls_layout.addWidget(self.stop_button)
        layout.addLayout(controls_layout)
        self.setLayout(layout)

        self.cap = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.nextFrame)
        self.fps = 30
        self.isPlaying = False
        self.videoPath = ""

        # Tambahkan properti untuk motion data jika diperlukan di masa depan
        self.motion_data = {}

    def loadMotionData(self, motion_file: str):
        """
        Memuat data motion dari file text.
        Format per baris: frame_number,dx,dy
        """
        self.motion_data = {}
        if not os.path.exists(motion_file):
            logger.warning(f"[OpenCV] Motion file {motion_file} tidak ditemukan.")
            return
        with open(motion_file, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(',')
                if len(parts) == 3:
                    try:
                        frame_no = int(parts[0])
                        dx = float(parts[1])
                        dy = float(parts[2])
                        self.motion_data[frame_no] = (dx, dy)
                    except ValueError:
                        logger.debug(f"[OpenCV] Gagal parse line: {line}")
                        continue
        logger.debug(f"[OpenCV] Motion data loaded: {len(self.motion_data)} entries.")

    def loadVideoFile(self, video_path: str):
        fixed_path = os.path.abspath(video_path).replace("\\", "/")
        logger.debug(f"[OpenCV] loadVideoFile: {fixed_path}")
        logger.debug(f"[OpenCV] Path exists? {os.path.exists(fixed_path)}")

        if self.cap is not None:
            logger.debug("[OpenCV] Releasing previous capture.")
            self.cap.release()

        self.videoPath = fixed_path
        self.cap = cv2.VideoCapture(fixed_path)
        logger.debug(f"[OpenCV] After VideoCapture, isOpened? {self.cap.isOpened()}")

        if self.cap.isOpened():
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.fps = fps if fps > 0 else 30
            self.timer.stop()  # pastikan timer berhenti
            self.isPlaying = False
            self.videoLabel.setText("")
            logger.debug(f"[OpenCV] loadVideoFile success. FPS={self.fps}")
        else:
            self.videoLabel.setText("OpenCV Player (failed to load)")
            logger.warning(f"[OpenCV] Gagal membuka video: {fixed_path}")

    def playPause(self):
        if self.isPlaying:
            self.pauseVideo()
        else:
            self.playVideo()

    def playVideo(self):
        logger.debug("[OpenCV] playVideo()")
        if not self.cap or not self.cap.isOpened():
            logger.debug("[OpenCV] Capture is not open, reloading video.")
            if self.videoPath:
                self.loadVideoFile(self.videoPath)
            else:
                logger.debug("[OpenCV] No videoPath stored, cannot reload.")
        if self.cap and self.cap.isOpened():
            interval_ms = int(1000 / self.fps) if self.fps > 0 else 40
            self.timer.start(interval_ms)
            self.isPlaying = True
            self.play_button.setText("Pause")
            logger.debug("[OpenCV] Video playing.")
        else:
            logger.debug("[OpenCV] Video not opened or invalid. Show warning.")
            QMessageBox.warning(self, "Error", "Video belum dimuat atau gagal dibuka.")

    def pauseVideo(self):
        logger.debug("[OpenCV] pauseVideo()")
        self.timer.stop()
        self.isPlaying = False
        self.play_button.setText("Play")

    def stopVideo(self):
        logger.debug("[OpenCV] stopVideo()")
        self.timer.stop()
        self.isPlaying = False
        self.play_button.setText("Play")
        if self.cap:
            logger.debug("[OpenCV] Releasing capture in stopVideo().")
            self.cap.release()
            self.cap = None
        self.videoLabel.clear()
        self.videoLabel.setText("OpenCV Player")
        logger.debug("[OpenCV] Video stopped.")

    def nextFrame(self):
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                current_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
                logger.debug(f"[OpenCV] Processing frame: {current_frame}")
                if self.motion_data:
                    if current_frame in self.motion_data:
                        dx, dy = self.motion_data[current_frame]
                        logger.debug(f"[OpenCV] Motion data for frame {current_frame}: dx={dx}, dy={dy}")
                        h, w = frame.shape[:2]
                        center = (w // 2, h // 2)
                        scale = 20  # Sesuaikan skala jika perlu
                        arrow_tip = (int(center[0] + dx * scale), int(center[1] + dy * scale))
                        cv2.arrowedLine(frame, center, arrow_tip, (0, 0, 255), 2)
                        cv2.putText(frame, f"dx: {dx:.2f}, dy: {dy:.2f}", (10, 30),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                    else:
                        logger.debug(f"[OpenCV] No motion data for frame {current_frame}")
                else:
                    logger.debug("[OpenCV] Motion data not loaded.")

                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = frame.shape
                bytesPerLine = ch * w
                qImg = QImage(frame.data, w, h, bytesPerLine, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qImg)
                self.videoLabel.setPixmap(
                    pixmap.scaled(
                        self.videoLabel.size(),
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )
            else:
                logger.debug("[OpenCV] nextFrame: ret=False, stopping video.")
                self.stopVideo()
