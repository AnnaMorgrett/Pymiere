# File: gui/components/video_list_item_widget.py

from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QProgressBar, QSizePolicy
from PySide6.QtCore import Qt

class VideoListItemWidget(QWidget):
    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(10)

        # Hanya menampilkan informasi teks (misalnya nama file dan durasi)
        self.infoLabel = QLabel(text)
        self.infoLabel.setWordWrap(True)
        main_layout.addWidget(self.infoLabel)

        # Progress bar untuk menunjukkan status pemrosesan video
        self.progressBar = QProgressBar()
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(0)
        self.progressBar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        main_layout.addWidget(self.progressBar)

    def updateProgress(self, progress: int, fps: float):
        self.progressBar.setValue(progress)
        self.progressBar.setFormat(f"{progress}% - {fps:.2f} fps")
