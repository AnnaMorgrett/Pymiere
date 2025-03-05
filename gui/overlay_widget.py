from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QRect, QPoint
from PySide6.QtGui import QPainter, QPen, QColor

class OverlayWidget(QWidget):
    """
    A transparent widget that draws an arrow indicating motion (dx, dy).
    This is shown/hidden by VideoInspector based on threshold checks.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setWindowFlags(Qt.Widget | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setStyleSheet("background: transparent;")

        self.dx = 0.0
        self.dy = 0.0
        self.arrow_visible = False

    def clearArrows(self):
        self.dx = 0.0
        self.dy = 0.0
        self.arrow_visible = False
        self.update()

    def updateArrow(self, dx: float, dy: float):
        self.dx = dx
        self.dy = dy
        self.arrow_visible = True
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Ensure we fill the parent area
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

        # Scale dx, dy for visualization
        scale = 5.0
        end_x = center_x + int(self.dx * scale)
        end_y = center_y + int(self.dy * scale)

        painter.drawLine(center_x, center_y, end_x, end_y)

    def showEvent(self, event):
        super().showEvent(event)
        self.setGeometry(self.parent().rect())
