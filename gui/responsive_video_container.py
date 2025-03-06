from PySide6.QtWidgets import QWidget, QVBoxLayout, QSizePolicy
from PySide6.QtCore import Qt
from PySide6.QtMultimediaWidgets import QVideoWidget

class ResponsiveVideoContainer(QWidget):
    """
    Container responsif yang meniru konsep iframe responsif di HTML.
    Container ini memaksa aspect ratio tertentu (default 16:9) dengan
    menggunakan metode heightForWidth, sehingga video di dalamnya dapat
    membesar dan mengecil sesuai ukuran container tanpa distorsi.
    """
    def __init__(self, aspect_ratio=16/9, parent=None):
        super().__init__(parent)
        self.aspect_ratio = aspect_ratio

        # Buat QVideoWidget di dalam container
        self.video_widget = QVideoWidget()
        # Pilih mode aspek: gunakan Qt.KeepAspectRatio untuk menjaga rasio (mungkin ada black bars)
        # atau Qt.KeepAspectRatioByExpanding untuk mengisi container (akan crop jika rasio beda)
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
