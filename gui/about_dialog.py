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
            "<p>This application is proprietary software. However, it utilizes several libraries that are licensed under the GNU Lesser General Public License (LGPL).</p>"
            "<h3>LGPL Licensed Components:</h3>"
            "<ul>"
            "<li>pymediainfo</li>"
            "<li>OpenCV (cv2)</li>"
            "<li>GPUtil</li>"
            "<li>PySide6</li>"
            "<li>PSUtil</li>"
            "</ul>"
            "<p>A complete copy of the LGPL license is provided in the file <strong>LICENSE</strong> included with this distribution.</p>"
            "<p>Users have the right to modify or replace the LGPL components as permitted under the LGPL. For further information, please consult the documentation or contact the developer.</p>"
        )

        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setHtml(about_text)
        layout.addWidget(text_edit)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button, alignment=Qt.AlignRight)
