from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QProgressBar, QSizePolicy
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt

class VideoListItemWidget(QWidget):
    """
    Widget custom untuk menampilkan thumbnail, informasi, dan progress
    pada playlist.
    """
    def __init__(self, thumbnail: QPixmap, text: str, parent=None):
        super().__init__(parent)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(10)

        self.thumbnailLabel = QLabel()
        self.thumbnailLabel.setPixmap(thumbnail)
        self.thumbnailLabel.setMinimumSize(120, 68)
        self.thumbnailLabel.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.thumbnailLabel)

        right_layout = QVBoxLayout()
        self.infoLabel = QLabel(text)
        self.infoLabel.setWordWrap(True)
        right_layout.addWidget(self.infoLabel)

        self.progressBar = QProgressBar()
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(0)
        self.progressBar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        right_layout.addWidget(self.progressBar)

        main_layout.addLayout(right_layout)

    def updateProgress(self, progress: int, fps: float):
        self.progressBar.setValue(progress)
        self.progressBar.setFormat(f"{progress}% - {fps:.2f} fps")
