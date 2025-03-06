from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSizePolicy
)
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from core.logger import logger
from utils.motion_file_manager import load_motion_data
from gui.overlay import OverlayWidget
from gui.responsive_video_container import ResponsiveVideoContainer

class VideoInspector(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Video Inspector")
        self.resize(1000, 600)

        # Setup QMediaPlayer dan Audio
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        # Gunakan ResponsiveVideoContainer agar tampilan video responsif
        self.container = ResponsiveVideoContainer(aspect_ratio=16/9, parent=self)
        self.player.setVideoOutput(self.container.video_widget)

        # Overlay untuk menggambar motion vector (arrow)
        self.overlay = OverlayWidget(parent=self.container.video_widget)
        self.overlay.raise_()

        # Layout utama
        main_layout = QVBoxLayout(self)
        # Tambahkan container responsif dengan stretch agar mengisi ruang sebanyak mungkin
        main_layout.addWidget(self.container, stretch=1)

        # Bagian kontrol: tombol play, stop, dan label motion
        controls_layout = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.playPause)
        controls_layout.addWidget(self.play_button)

        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stopVideo)
        controls_layout.addWidget(self.stop_button)

        # Label untuk menampilkan data motion: (frame_index, dx, dy)
        self.motion_label = QLabel("Frame: -, dx: -, dy: -")
        controls_layout.addWidget(self.motion_label)

        main_layout.addLayout(controls_layout)

        # Variabel status
        self.isPlaying = False
        self.raw_data = {}  # Dictionary {frame: (dx, dy)}
        self.threshold_value = 10

        # Setiap perubahan posisi video akan mengupdate overlay dan label motion
        self.player.positionChanged.connect(self.on_position_changed)

    def loadVideoFile(self, video_path: str, raw_data_list=None):
        logger.debug(f"Loading video in QMediaPlayer: {video_path}")
        self.stopVideo()

        # Baca data motion dari file .txt (jika ada)
        loaded_data = load_motion_data(video_path)
        if loaded_data:
            self.raw_data = loaded_data
        else:
            # Fallback jika file tidak ada
            if raw_data_list:
                self.raw_data = {f: (dx, dy) for (f, dx, dy) in raw_data_list}
            else:
                self.raw_data = {}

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

    @Slot(int)
    def on_position_changed(self, position_ms: int):
        """
        Setiap kali posisi video berubah, hitung frame index berdasarkan frame rate (misal 25 fps),
        kemudian cari data motion (dx, dy) di dictionary raw_data.
        Jika gerakan melebihi threshold, overlay akan di-update.
        Juga, label motion akan menampilkan (frame_index, dx, dy).
        """
        if not self.raw_data:
            self.motion_label.setText("Frame: -, dx: -, dy: -")
            self.overlay.clearOverlay()
            return

        # Asumsi frame_rate default 25.0; jika tersedia metadata, bisa diambil dari sana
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
