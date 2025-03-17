"""
qmedia_inspector.py
This module provides the QMediaVideoInspector class, which uses QMediaPlayer
for video playback and displays a thumbnail for live preview. Debug logging is
added throughout for tracing.
"""

import os
import sys
import cv2
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtGui import QImage, QPixmap
from gui.components.responsive_video_container import ResponsiveVideoContainer
from core.logger import logger
from utils.motion_file_manager import load_motion_data
from utils.file_utils import generate_thumbnail
from config import THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT


class QMediaVideoInspector(QWidget):
    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.live_thumbnail = live_thumbnail
        self.setWindowTitle("Video Inspector - QMediaPlayer")
        self.resize(1000, 600)

        exe_path = os.path.abspath(sys.executable).replace("\\", "/")
        logger.debug(f"[QMedia] __init__ in {exe_path}")
        logger.debug(
            f"[QMedia] OpenCV version: {cv2.__version__ if 'cv2' in sys.modules else 'N/A'}"
        )

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        self.container = ResponsiveVideoContainer(aspect_ratio=16 / 9, parent=self)
        self.player.setVideoOutput(self.container.video_widget)

        self.thumbnailLabel = QLabel(self.container)
        self.thumbnailLabel.setAlignment(Qt.AlignCenter)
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
        self.setLayout(main_layout)

        self.isPlaying = False
        self.raw_data = {}
        self.threshold_value = 10

        self.player.positionChanged.connect(self.on_position_changed)
        self.player.playbackStateChanged.connect(self.on_playback_state_changed)
        logger.debug("[QMedia] QMediaVideoInspector initialized.")

    def loadVideoFile(self, video_path: str, raw_data_list=None, metadata=None):
        fixed_path = os.path.abspath(video_path).replace("\\", "/")
        logger.debug(f"[QMedia] loadVideoFile called with {fixed_path}")
        logger.debug(f"[QMedia] Path exists? {os.path.exists(fixed_path)}")
        self.stopVideo()

        # Try to load motion data from file if available
        loaded_data = load_motion_data(fixed_path)
        if loaded_data:
            logger.debug(
                f"[QMedia] Found motion data from file. len={len(loaded_data)}"
            )
            self.raw_data = loaded_data
        else:
            if raw_data_list:
                logger.debug(f"[QMedia] Using raw_data_list. len={len(raw_data_list)}")
                self.raw_data = {f: (dx, dy) for (f, dx, dy) in raw_data_list}
            else:
                logger.debug("[QMedia] No motion data available.")
                self.raw_data = {}

        self.player.setSource(QUrl.fromLocalFile(fixed_path))
        self.audio_output.setVolume(1.0)
        logger.debug(f"[QMedia] setSource to {fixed_path}")
        self.play_button.setText("Play")
        self.isPlaying = False

        if self.live_thumbnail:
            thumb = generate_thumbnail(
                fixed_path,
                thumb_width=THUMBNAIL_WIDTH,
                thumb_height=THUMBNAIL_HEIGHT,
                last_frame=False,
            )
            if not thumb.isNull():
                logger.debug("[QMedia] Thumbnail generated successfully.")
                # Convert QImage to QPixmap before setting it on the label
                self.thumbnailLabel.setPixmap(QPixmap.fromImage(thumb))
                self.thumbnailLabel.show()
            else:
                logger.debug("[QMedia] Thumbnail generation failed.")
                self.thumbnailLabel.clear()

        if metadata and "width" in metadata and "height" in metadata:
            w = metadata["width"]
            h = metadata["height"]
            logger.debug(f"[QMedia] Setting aspect ratio: {w}x{h}")
            if h > 0 and w > 0:
                ratio = w / h
                self.container.setAspectRatio(ratio)

    def setThreshold(self, value: int) -> None:
        self.threshold_value = value
        logger.debug(f"[QMedia] setThreshold: {value}")

    def playPause(self) -> None:
        if self.isPlaying:
            self.pauseVideo()
        else:
            self.playVideo()

    def playVideo(self) -> None:
        logger.debug("[QMedia] playVideo()")
        self.player.play()
        self.isPlaying = True
        self.play_button.setText("Pause")
        logger.debug("[QMedia] Video playing.")

    def pauseVideo(self) -> None:
        logger.debug("[QMedia] pauseVideo()")
        self.player.pause()
        self.isPlaying = False
        self.play_button.setText("Play")
        logger.debug("[QMedia] Video paused.")

    def stopVideo(self) -> None:
        logger.debug("[QMedia] stopVideo()")
        self.player.stop()
        self.isPlaying = False
        self.play_button.setText("Play")
        logger.debug("[QMedia] Video stopped.")
        if self.live_thumbnail and self.thumbnailLabel.pixmap():
            self.thumbnailLabel.show()

    @Slot(int)
    def on_position_changed(self, position_ms: int):
        if not self.raw_data:
            self.motion_label.setText("Frame: -, dx: -, dy: -")
            return
        frame_rate = 25.0
        frame_index = int((position_ms / 1000.0) * frame_rate)
        dx, dy = self.raw_data.get(frame_index, (0.0, 0.0))
        self.motion_label.setText(f"Frame: {frame_index}, dx: {dx:.2f}, dy: {dy:.2f}")

    @Slot(int)
    def on_playback_state_changed(self, state):
        from PySide6.QtMultimedia import QMediaPlayer

        if state == QMediaPlayer.PlayingState:
            logger.debug("[QMedia] StateChanged: PlayingState")
            if self.live_thumbnail:
                self.thumbnailLabel.hide()
        elif state == QMediaPlayer.PausedState:
            logger.debug("[QMedia] StateChanged: PausedState")
        elif state == QMediaPlayer.StoppedState:
            logger.debug("[QMedia] StateChanged: StoppedState")
            if self.live_thumbnail and self.thumbnailLabel.pixmap():
                self.thumbnailLabel.show()
