from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSizePolicy
)
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from gui.components.responsive_video_container import ResponsiveVideoContainer
from gui.components.overlay import OverlayWidget
from core.logger import logger
from utils.motion_file_manager import load_motion_data
from utils.file_utils import generate_thumbnail

class VideoInspector(QWidget):
    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.live_thumbnail = live_thumbnail
        self.setWindowTitle("Video Inspector")
        self.resize(1000, 600)

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        self.container = ResponsiveVideoContainer(aspect_ratio=16/9, parent=self)
        self.player.setVideoOutput(self.container.video_widget)

        self.overlay = OverlayWidget(parent=self.container.video_widget)
        self.overlay.raise_()

        self.thumbnailLabel = QLabel(self.container)
        self.thumbnailLabel.setAlignment(Qt.AlignCenter)
        self.thumbnailLabel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.thumbnailLabel.setStyleSheet("background-color: black;")
        if self.live_thumbnail:
            self.thumbnailLabel.show()
        else:
            self.thumbnailLabel.hide()

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(self.container, stretch=1)

        controls_layout = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.playPause)
        controls_layout.addWidget(self.play_button)

        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stopVideo)
        controls_layout.addWidget(self.stop_button)

        self.motion_label = QLabel("Frame: -, dx: -, dy: -")
        controls_layout.addWidget(self.motion_label)

        main_layout.addLayout(controls_layout)

        self.isPlaying = False
        self.raw_data = {}
        self.threshold_value = 10

        self.player.positionChanged.connect(self.on_position_changed)
        self.player.playbackStateChanged.connect(self.on_playback_state_changed)

    def loadVideoFile(self, video_path: str, raw_data_list=None, metadata=None):
        logger.debug(f"Loading video in QMediaPlayer: {video_path}")
        self.stopVideo()

        loaded_data = load_motion_data(video_path)
        if loaded_data:
            self.raw_data = loaded_data
        else:
            if raw_data_list:
                self.raw_data = {f: (dx, dy) for (f, dx, dy) in raw_data_list}
            else:
                self.raw_data = {}

        self.player.setSource(QUrl.fromLocalFile(video_path))
        self.audio_output.setVolume(1.0)
        self.overlay.clearOverlay()
        self.play_button.setText("Play")
        self.isPlaying = False

        if self.live_thumbnail:
            thumb = generate_thumbnail(video_path, thumb_width=320, thumb_height=180, last_frame=False)
            if not thumb.isNull():
                self.thumbnailLabel.setPixmap(thumb)
                self.thumbnailLabel.show()
            else:
                self.thumbnailLabel.clear()
        else:
            self.thumbnailLabel.hide()

        if metadata and 'width' in metadata and 'height' in metadata:
            w = metadata['width']
            h = metadata['height']
            if h > 0 and w > 0:
                ratio = w / h
                self.container.setAspectRatio(ratio)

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
        if self.live_thumbnail and self.thumbnailLabel.pixmap():
            self.thumbnailLabel.show()

    @Slot(int)
    def on_position_changed(self, position_ms: int):
        if not self.raw_data:
            self.motion_label.setText("Frame: -, dx: -, dy: -")
            self.overlay.clearOverlay()
            return

        frame_rate = 25.0
        frame_index = int((position_ms / 1000.0) * frame_rate)

        dx, dy = 0.0, 0.0
        if frame_index in self.raw_data:
            dx, dy = self.raw_data[frame_index]
            if abs(dx) > self.threshold_value or abs(dy) > self.threshold_value:
                self.overlay.updateOverlay(dx, dy)
            else:
                self.overlay.clearOverlay()
        else:
            self.overlay.clearOverlay()

        self.motion_label.setText(f"Frame: {frame_index}, dx: {dx:.2f}, dy: {dy:.2f}")

    @Slot(int)
    def on_playback_state_changed(self, state):
        from PySide6.QtMultimedia import QMediaPlayer
        if state == QMediaPlayer.PlayingState:
            if self.live_thumbnail:
                self.thumbnailLabel.hide()
        elif state == QMediaPlayer.StoppedState:
            if self.live_thumbnail and self.thumbnailLabel.pixmap():
                self.thumbnailLabel.show()
