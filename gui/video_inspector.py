from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from gui.overlay import OverlayWidget
from core.logger import logger

class VideoInspector(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Video Inspector")
        self.resize(800, 600)
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.video_widget = QVideoWidget()
        self.player.setVideoOutput(self.video_widget)
        self.overlay = OverlayWidget(parent=self.video_widget)
        self.overlay.raise_()

        main_layout = QVBoxLayout(self)
        video_layout = QHBoxLayout()
        video_layout.addWidget(self.video_widget)
        main_layout.addLayout(video_layout)

        controls_layout = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.playPause)
        controls_layout.addWidget(self.play_button)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stopVideo)
        controls_layout.addWidget(self.stop_button)
        self.fps_label = QLabel("FPS: 0")
        controls_layout.addWidget(self.fps_label)
        main_layout.addLayout(controls_layout)

        self.isPlaying = False
        self.raw_data = {}
        self.threshold_value = 10

    def loadVideoFile(self, video_path: str, raw_data_list):
        logger.debug(f"Loading video in QMediaPlayer: {video_path}")
        self.stopVideo()
        self.raw_data = {frame: (dx, dy) for (frame, dx, dy) in raw_data_list}
        self.player.setSource(QUrl.fromLocalFile(video_path))
        self.audio_output.setVolume(1.0)
        self.overlay.clearOverlay()
        self.isPlaying = False
        self.play_button.setText("Play")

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
        self.play_button.setText("Pause")
        logger.debug("Video playing.")

    def pauseVideo(self) -> None:
        self.player.pause()
        self.isPlaying = False
        self.play_button.setText("Play")
        logger.debug("Video paused.")

    def stopVideo(self) -> None:
        self.player.stop()
        self.isPlaying = False
        self.play_button.setText("Play")
        logger.debug("Video stopped.")
