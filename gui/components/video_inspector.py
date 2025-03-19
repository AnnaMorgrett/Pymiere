from PySide6.QtWidgets import QWidget, QVBoxLayout, QTabWidget
from gui.components.opencv_inspector import OpenCVVideoInspector
from gui.components.qmedia_inspector import QMediaVideoInspector


class VideoInspector(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.tabWidget = QTabWidget(self)
        self.qmediaInspector = QMediaVideoInspector(live_thumbnail=True)
        self.opencvInspector = OpenCVVideoInspector()
        self.tabWidget.addTab(self.qmediaInspector, "QMedia Player")
        self.tabWidget.addTab(self.opencvInspector, "OpenCV Player")

        layout = QVBoxLayout(self)
        layout.addWidget(self.tabWidget)
        self.setLayout(layout)
