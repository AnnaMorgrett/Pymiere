import os
import time
from PySide6.QtWidgets import (
    QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QLabel, QSizePolicy
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from core.logger import logger
from typing import List, Tuple
from gui.overlay_widget import OverlayWidget

class VideoInspector(QWidget):
    """
    Video Inspector that keeps the original ratio,
    expands to fill space, and uses the same dark background
    for any letterboxing or pillarboxing.
    """
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Video Inspector")
        self.resize(1000, 600)

        # Create player and audio
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        # QVideoWidget to show the video
        self.video_widget = QVideoWidget()
        # Keep original aspect ratio (letterbox/pillarbox)
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        # Match main window's background color (#1e1e1e or similar)
        self.video_widget.setStyleSheet("background-color: #1e1e1e;")
        # Expand to fill available space
        self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.player.setVideoOutput(self.video_widget)

        # Optional overlay for motion arrows
        self.overlay = OverlayWidget(parent=self.video_widget)

        # Layout
        main_layout = QVBoxLayout(self)

        # We'll put the video widget in a horizontal layout with stretch
        video_layout = QHBoxLayout()
        video_layout.addStretch()
        video_layout.addWidget(self.video_widget)
        video_layout.addStretch()
        main_layout.addLayout(video_layout)

        # Controls
        control_layout = QHBoxLayout()
        self.playButton = QPushButton("Play")
        self.playButton.clicked.connect(self.playPause)
        control_layout.addWidget(self.playButton)

        self.stopButton = QPushButton("Stop")
        self.stopButton.clicked.connect(self.stopVideo)
        control_layout.addWidget(self.stopButton)

        self.fps_label = QLabel("FPS: 0")
        control_layout.addWidget(self.fps_label)

        main_layout.addLayout(control_layout)

        # Internal variables
        self.isPlaying = False
        self.raw_data = {}
        self.threshold_value = 10
        self.frame_rate = 25.0
        self.last_time = time.time()
        self.fps_count = 0

    def loadVideoFile(self, video_path: str, raw_data_list: List[Tuple[int, float, float]]) -> None:
        """
        Load a video file (with audio) and the corresponding raw motion data.
        """
        norm_path = os.path.normpath(video_path)
        logger.debug("Loading video: %s", norm_path)

        self.stopVideo()
        self.raw_data = {frame: (dx, dy) for (frame, dx, dy) in raw_data_list}

        self.player.setSource(QUrl.fromLocalFile(norm_path))
        self.audio_output.setVolume(1.0)

        # Reset overlay
        self.overlay.clearArrows()
        self.overlay.hide()

        self.isPlaying = False
        self.playButton.setText("Play")
        self.last_time = time.time()
        self.fps_count = 0
        self.fps_label.setText("FPS: 0")

    def setThreshold(self, value: int) -> None:
        self.threshold_value = value

    def playPause(self) -> None:
        if self.isPlaying:
            self.pauseVideo()
        else:
            self.playVideo()

    def playVideo(self) -> None:
        self.player.play()
        self.isPlaying = True
        self.playButton.setText("Pause")
        logger.debug("Video playing.")

    def pauseVideo(self) -> None:
        self.player.pause()
        self.isPlaying = False
        self.playButton.setText("Play")
        logger.debug("Video paused.")

    def stopVideo(self) -> None:
        self.player.stop()
        self.isPlaying = False
        self.playButton.setText("Play")
        logger.debug("Video stopped.")
