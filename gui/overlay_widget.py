from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen, QColor

class OverlayWidget(QWidget):
    """
    A transparent overlay for drawing bounding boxes, arrows, or other inferences
    on top of a QVideoWidget in the Inspector.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setWindowFlags(Qt.Widget | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setStyleSheet("background: transparent;")

        self.dx = 0.0
        self.dy = 0.0
        self.arrow_visible = False

    def clearOverlay(self):
        self.dx = 0.0
        self.dy = 0.0
        self.arrow_visible = False
        self.update()

    def updateOverlay(self, dx: float, dy: float):
        self.dx = dx
        self.dy = dy
        self.arrow_visible = True
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.parent():
            self.setGeometry(self.parent().rect())

    def paintEvent(self, event):
        if not self.arrow_visible:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor("green"))
        pen.setWidth(3)
        painter.setPen(pen)

        center_x = self.width() // 2
        center_y = self.height() // 2
        scale = 5.0
        end_x = center_x + int(self.dx * scale)
        end_y = center_y + int(self.dy * scale)
        painter.drawLine(center_x, center_y, end_x, end_y)
