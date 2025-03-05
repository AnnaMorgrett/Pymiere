from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
from PySide6.QtCore import Qt

def create_about_dialog(parent=None) -> QDialog:
    dialog = QDialog(parent)
    dialog.setWindowTitle("About")
    dialog.setMinimumSize(600, 400)

    layout = QVBoxLayout(dialog)

    about_text = (
        "<h2>Premiere Marker Generator</h2>"
        "<p>This application uses LGPL libraries like pymediainfo, OpenCV, PySide6, etc.</p>"
    )

    text_edit = QTextEdit()
    text_edit.setReadOnly(True)
    text_edit.setHtml(about_text)
    layout.addWidget(text_edit)

    close_button = QPushButton("Close")
    close_button.clicked.connect(dialog.accept)
    layout.addWidget(close_button, alignment=Qt.AlignRight)
    
    return dialog
