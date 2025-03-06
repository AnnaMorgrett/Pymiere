from .plugin_interface import IPlugin
from PySide6.QtWidgets import QPushButton, QMessageBox
from core.logger import logger

class SamplePlugin(IPlugin):
    def register(self, main_window) -> None:
        btn = QPushButton("Hello from Plugin")
        btn.clicked.connect(self.show_message)
        # Tambahkan tombol ke layout di inspectorPage jika memungkinkan
        if main_window.inspectorPage.layout().count() > 1:
            rightLayout = main_window.inspectorPage.layout().itemAt(1).layout()
            rightLayout.addWidget(btn)

    def show_message(self) -> None:
        logger.info("Plugin button clicked.")
        QMessageBox.information(None, "Plugin", "Hello from SamplePlugin!")
