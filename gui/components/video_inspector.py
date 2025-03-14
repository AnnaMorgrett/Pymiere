import os
import sys
import cv2
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QSizePolicy,
    QMessageBox,
)
from PySide6.QtCore import Qt, QUrl, Slot, QTimer
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtGui import QImage, QPixmap
from gui.components.responsive_video_container import ResponsiveVideoContainer
from core.logger import logger
from utils.motion_file_manager import load_motion_data
from utils.file_utils import generate_thumbnail
from config import LIVE_THUMBNAIL_ENABLED, THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT


# Inspector menggunakan QMediaPlayer
class QMediaVideoInspector(QWidget):
    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.live_thumbnail = live_thumbnail
        self.setWindowTitle("Video Inspector - QMediaPlayer")
        self.resize(1000, 600)

        logger.debug(f"[QMedia] __init__ in {sys.executable}")
        logger.debug(
            f"[QMedia] OpenCV version? {cv2.__version__ if 'cv2' in sys.modules else 'N/A'}"
        )

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        # Menggunakan ResponsiveVideoContainer untuk output video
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

    def loadVideoFile(self, video_path: str, raw_data_list=None, metadata=None):
        # Normalisasi path: gunakan normpath dan ganti backslash dengan forward slash
        normalized_path = os.path.normpath(video_path).replace("\\", "/")
        logger.debug(f"[QMedia] loadVideoFile called with {video_path}")
        logger.debug(f"[QMedia] Normalized path: {normalized_path}")
        logger.debug(f"[QMedia] Path exists? {os.path.exists(normalized_path)}")
        self.stopVideo()

        loaded_data = load_motion_data(normalized_path)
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

        self.player.setSource(QUrl.fromLocalFile(normalized_path))
        self.audio_output.setVolume(1.0)
        logger.debug(f"[QMedia] setSource to {normalized_path}")
        self.play_button.setText("Play")
        self.isPlaying = False

        if self.live_thumbnail:
            thumb = generate_thumbnail(
                normalized_path,
                thumb_width=THUMBNAIL_WIDTH,
                thumb_height=THUMBNAIL_HEIGHT,
                last_frame=False,
            )
            if not thumb.isNull():
                logger.debug("[QMedia] Thumbnail generated successfully.")
                self.thumbnailLabel.setPixmap(thumb)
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


class OpenCVVideoInspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Video Inspector - OpenCV Player")
        self.resize(1000, 600)
        logger.debug(f"[OpenCV] __init__ in {sys.executable}")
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

    def loadVideoFile(self, video_path: str):
        normalized_path = os.path.abspath(video_path).replace("\\", "/")
        logger.debug(f"[OpenCV] loadVideoFile: {video_path}")
        logger.debug(f"[OpenCV] Normalized path: {normalized_path}")
        logger.debug(f"[OpenCV] Path exists? {os.path.exists(normalized_path)}")

        if self.cap is not None:
            logger.debug("[OpenCV] Releasing previous capture.")
            self.cap.release()

        self.videoPath = normalized_path
        self.cap = cv2.VideoCapture(normalized_path)
        logger.debug(f"[OpenCV] After VideoCapture, isOpened? {self.cap.isOpened()}")

        if self.cap.isOpened():
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            self.fps = fps if fps > 0 else 30
            self.timer.stop()
            self.isPlaying = False
            self.videoLabel.setText("")
            logger.debug(f"[OpenCV] loadVideoFile success. FPS={self.fps}")
        else:
            self.videoLabel.setText("OpenCV Player (failed to load)")
            logger.warning(f"[OpenCV] Gagal membuka video: {normalized_path}")

    def playPause(self):
        if self.isPlaying:
            self.pauseVideo()
        else:
            self.playVideo()

    def playVideo(self):
        logger.debug("[OpenCV] playVideo()")
        # Jika capture belum ada, coba muat ulang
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
        # Rilis capture hanya jika memang diinginkan untuk reset video.
        # Jika Anda ingin memulai kembali dari awal, Anda bisa melewati pelepasan capture.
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
