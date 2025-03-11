from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QMenuBar, QMenu
from PySide6.QtGui import QAction
from gui.components.folder_processor import FolderProcessorWidget
from gui.components.system_monitor_widget import SystemMonitorWidget
from gui.components.about_dialog import create_about_dialog
from core.logger import logger

class ExplorerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Explorer")
        self.resize(800, 600)
        
        # Menu bar
        menu_bar = QMenuBar(self)
        help_menu = QMenu("Help", self)
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        menu_bar.addMenu(help_menu)
        self.setMenuBar(menu_bar)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Folder processor widget (berisi list folder & progress processing video)
        self.folderProcessor = FolderProcessorWidget(live_thumbnail=True)
        layout.addWidget(self.folderProcessor)
        
        # System monitor widget di bagian bawah
        self.system_monitor = SystemMonitorWidget()
        layout.addWidget(self.system_monitor)
    
    def show_about(self) -> None:
        dialog = create_about_dialog(self)
        dialog.exec()

# Jika ingin menjalankan window ini secara mandiri:
if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    import sys
    app = QApplication(sys.argv)
    window = ExplorerWindow()
    window.show()
    sys.exit(app.exec())
