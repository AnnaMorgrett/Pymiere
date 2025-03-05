from .plugin_interface import IPlugin
from PySide6.QtWidgets import QPushButton, QMessageBox
from core.logger import logger

class SamplePlugin(IPlugin):
    """
    A sample plugin that adds a button to the Inspector page.
    """
    def register(self, main_window) -> None:
        btn = QPushButton("Hello from Plugin")
        btn.clicked.connect(self.show_message)
        if main_window.inspectorPage.layout().count() > 1:
            rightLayout = main_window.inspectorPage.layout().itemAt(1).layout()
            rightLayout.addWidget(btn)

    def show_message(self) -> None:
        logger.info("Plugin button clicked.")
        QMessageBox.information(None, "Plugin", "Hello from SamplePlugin!")
