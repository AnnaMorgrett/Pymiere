import os
import sys
import cv2
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QMessageBox,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from core.logger import logger
from utils.motion_file_manager import load_motion_data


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
        self.motion_data = {}

    def loadVideoFile(self, video_path: str):
        fixed_path = os.path.abspath(video_path).replace("\\", "/")
        logger.debug(f"[OpenCV] loadVideoFile: {fixed_path}")
        if self.cap is not None:
            self.cap.release()
        self.videoPath = fixed_path
        self.cap = cv2.VideoCapture(fixed_path)
        logger.debug(f"[OpenCV] After VideoCapture, isOpened? {self.cap.isOpened()}")

        loaded_json = load_motion_data(fixed_path)
        if loaded_json and isinstance(loaded_json, dict):
            # loaded_json has keys: video_path, metadata, motion_data
            motion_list = loaded_json.get("motion_data", [])
            # Convert list of [frame, dx, dy] to {frame: (dx, dy)} if needed
            self.motion_data = {fr: (dx, dy) for (fr, dx, dy) in motion_list}
            logger.debug(
                f"[OpenCV] Motion data loaded: {len(self.motion_data)} entries."
            )
        else:
            logger.debug(f"[OpenCV] No motion data found for {fixed_path}.")
            self.motion_data = {}

        if self.cap.isOpened():
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.fps = fps if fps > 0 else 30
            self.timer.stop()
            self.isPlaying = False
            self.videoLabel.setText("")
            logger.debug(f"[OpenCV] loadVideoFile success. FPS={self.fps}")
        else:
            self.videoLabel.setText("OpenCV Player (failed to load)")
            logger.warning(f"[OpenCV] Failed to open video: {fixed_path}")

    def playPause(self):
        if self.isPlaying:
            self.pauseVideo()
        else:
            self.playVideo()

    def playVideo(self):
        if not self.cap or not self.cap.isOpened():
            if self.videoPath:
                self.loadVideoFile(self.videoPath)
            else:
                QMessageBox.warning(self, "Error", "No video file loaded.")
                return
        if self.cap and self.cap.isOpened():
            interval_ms = int(1000 / self.fps) if self.fps > 0 else 40
            self.timer.start(interval_ms)
            self.isPlaying = True
            self.play_button.setText("Pause")
        else:
            QMessageBox.warning(self, "Error", "Video not loaded or failed to open.")

    def pauseVideo(self):
        self.timer.stop()
        self.isPlaying = False
        self.play_button.setText("Play")

    def stopVideo(self):
        self.timer.stop()
        self.isPlaying = False
        self.play_button.setText("Play")
        if self.cap:
            self.cap.release()
            self.cap = None
        self.videoLabel.clear()
        self.videoLabel.setText("OpenCV Player")

    def nextFrame(self):
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                current_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
                if current_frame in self.motion_data:
                    dx, dy = self.motion_data[current_frame]
                    h, w = frame.shape[:2]
                    center = (w // 2, h // 2)
                    scale = 20
                    arrow_tip = (
                        int(center[0] + dx * scale),
                        int(center[1] + dy * scale),
                    )
                    cv2.arrowedLine(frame, center, arrow_tip, (0, 0, 255), 2)
                    cv2.putText(
                        frame,
                        f"dx: {dx:.2f}, dy: {dy:.2f}",
                        (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 0, 255),
                        2,
                    )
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
                self.stopVideo()
