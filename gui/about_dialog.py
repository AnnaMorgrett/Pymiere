from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
from PySide6.QtCore import Qt

class AboutDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About")
        self.setMinimumSize(600, 400)

        layout = QVBoxLayout(self)

        about_text = (
            "<h2>Premiere Marker Generator</h2>"
            "<p>This application uses LGPL libraries like pymediainfo, OpenCV, PySide6, etc.</p>"
        )

        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setHtml(about_text)
        layout.addWidget(text_edit)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button, alignment=Qt.AlignRight)
