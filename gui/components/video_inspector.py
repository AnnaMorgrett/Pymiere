# File: gui/components/video_inspector.py

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from core.logger import logger
from utils.motion_file_manager import load_motion_data

class VideoInspector(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Video Inspector")
        self.resize(600, 400)

        # Variabel untuk menyimpan data motion yang sudah diproses
        self.raw_data = {}

        # Tampilan sederhana untuk menampilkan info video dan data motion
        layout = QVBoxLayout(self)
        self.infoLabel = QLabel("Video Information")
        layout.addWidget(self.infoLabel)
        self.motionLabel = QLabel("Motion Data: Not Loaded")
        layout.addWidget(self.motionLabel)

    def loadVideoFile(self, video_path: str, raw_data_list=None, metadata=None):
        """
        Fungsi ini mengambil data motion dari video (menggunakan load_motion_data)
        dan menampilkan informasi dasar video. Tidak ada pemutaran video,
        karena QMedia telah dihapus.
        """
        logger.debug(f"Loading video: {video_path}")
        loaded_data = load_motion_data(video_path)
        if loaded_data:
            self.raw_data = loaded_data
        else:
            if raw_data_list:
                self.raw_data = {f: (dx, dy) for (f, dx, dy) in raw_data_list}
            else:
                self.raw_data = {}

        # Tampilkan informasi dasar video
        info_text = f"Loaded video: {video_path}"
        if metadata:
            info_text += (
                f"\nResolution: {metadata.get('width', '?')}x{metadata.get('height', '?')}, "
                f"Frame rate: {metadata.get('frame_rate', '?')}"
            )
        self.infoLabel.setText(info_text)

        # Tampilkan contoh data motion (jika ada)
        if self.raw_data:
            sample_key = next(iter(self.raw_data))
            dx, dy = self.raw_data[sample_key]
            self.motionLabel.setText(f"Sample motion at frame {sample_key}: dx={dx:.2f}, dy={dy:.2f}")
        else:
            self.motionLabel.setText("No motion data available.")
