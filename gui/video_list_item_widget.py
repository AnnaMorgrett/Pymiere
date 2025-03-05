# video_list_item_widget.py
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QProgressBar
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt

class VideoListItemWidget(QWidget):
    """
    Custom widget that shows:
    - A thumbnail (QLabel)
    - A text label with filename/duration
    - A progress bar (for progress/fps)
    """
    def __init__(self, thumbnail: QPixmap, text: str, parent=None):
        super().__init__(parent)

        mainLayout = QHBoxLayout(self)
        mainLayout.setContentsMargins(5, 5, 5, 5)
        mainLayout.setSpacing(10)

        # Thumbnail label
        self.thumbnailLabel = QLabel()
        self.thumbnailLabel.setPixmap(thumbnail)
        # Ensure it doesn't get squashed
        self.thumbnailLabel.setMinimumSize(80, 45)
        self.thumbnailLabel.setAlignment(Qt.AlignCenter)
        mainLayout.addWidget(self.thumbnailLabel)

        # Text label
        self.textLabel = QLabel(text)
        self.textLabel.setWordWrap(True)  # allow multiline
        mainLayout.addWidget(self.textLabel, 1)

        # Progress bar
        layoutRight = QVBoxLayout()
        self.progressBar = QProgressBar()
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(0)
        layoutRight.addWidget(self.progressBar)

        mainLayout.addLayout(layoutRight)

    def updateProgress(self, progress: int, fps: float):
        """Update the progress bar and optionally show fps."""
        self.progressBar.setValue(progress)
        self.progressBar.setFormat(f"{progress}% - {fps:.2f} fps")
