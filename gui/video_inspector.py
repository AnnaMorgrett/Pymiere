from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from gui.overlay import OverlayWidget
from core.logger import logger
from utils.motion_file_manager import load_motion_data

class VideoInspector(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Video Inspector")
        self.resize(800, 600)

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        self.video_widget = QVideoWidget()
        # Hilangkan black bars dengan "KeepAspectRatioByExpanding" (crop sisi)
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatioByExpanding)

        self.player.setVideoOutput(self.video_widget)

        self.overlay = OverlayWidget(parent=self.video_widget)
        self.overlay.raise_()

        main_layout = QVBoxLayout(self)
        video_layout = QHBoxLayout()
        video_layout.addWidget(self.video_widget)
        main_layout.addLayout(video_layout)

        # Bagian kontrol
        controls_layout = QHBoxLayout()

        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.playPause)
        controls_layout.addWidget(self.play_button)

        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stopVideo)
        controls_layout.addWidget(self.stop_button)

        # Hapus baris FPS label
        # self.fps_label = QLabel("FPS: 0")
        # controls_layout.addWidget(self.fps_label)

        # Tambahkan label untuk menampilkan (frame_index, dx, dy)
        self.motion_label = QLabel("Frame: -, dx: -, dy: -")
        controls_layout.addWidget(self.motion_label)

        main_layout.addLayout(controls_layout)

        self.isPlaying = False
        self.raw_data = {}  # Dictionary {frame_index: (dx, dy)}
        self.threshold_value = 10

        # Hubungkan sinyal positionChanged untuk update overlay dan label
        self.player.positionChanged.connect(self.on_position_changed)

    def loadVideoFile(self, video_path: str, raw_data_list=None):
        logger.debug(f"Loading video in QMediaPlayer: {video_path}")
        self.stopVideo()

        # Baca data motion dari file .txt di subfolder 'scan'
        loaded_data = load_motion_data(video_path)
        if loaded_data:
            self.raw_data = loaded_data
        else:
            # Fallback ke raw_data_list jika file .txt tidak ada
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
        Dipanggil setiap kali posisi pemutaran berubah (milidetik).
        Update overlay jika gerakan melebihi threshold,
        dan tampilkan (frame_index, dx, dy) di self.motion_label.
        """
        if not self.raw_data:
            self.motion_label.setText("Frame: -, dx: -, dy: -")
            self.overlay.clearOverlay()
            return

        # Asumsi frame_rate = 25.0 (atau ambil dari metadata)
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

        # Tampilkan info (frame_index, dx, dy) di label
        self.motion_label.setText(f"Frame: {frame_index}, dx: {dx:.2f}, dy: {dy:.2f}")
