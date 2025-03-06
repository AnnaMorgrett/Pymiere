from PySide6.QtWidgets import QWidget, QVBoxLayout, QSizePolicy
from PySide6.QtCore import Qt
from PySide6.QtMultimediaWidgets import QVideoWidget

class ResponsiveVideoContainer(QWidget):
    """
    Container responsif yang meniru konsep iframe responsif di HTML.
    Mempertahankan aspect ratio (default 16:9) dengan metode heightForWidth.
    """
    def __init__(self, aspect_ratio=16/9, parent=None):
        super().__init__(parent)
        self.aspect_ratio = aspect_ratio

        self.video_widget = QVideoWidget()
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.video_widget)
        self.setLayout(layout)

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return int(width / self.aspect_ratio)

    def setAspectRatio(self, ratio: float):
        if ratio <= 0:
            ratio = 16/9
        self.aspect_ratio = ratio
        self.updateGeometry()
