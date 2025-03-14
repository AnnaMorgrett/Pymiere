from PySide6.QtWidgets import QWidget, QVBoxLayout, QStackedWidget, QMenuBar, QMenu
from PySide6.QtGui import QAction  # Perhatikan: QAction ada di QtGui
from core.logger import logger
from gui.windows.explorer import ExplorerWindow
from gui.windows.timeline import TimelineWindow
from gui.components.system_monitor_widget import SystemMonitorWidget
from gui.components.about_dialog import create_about_dialog


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("mainWindow")
        self.setWindowTitle("Premiere Marker Generator")
        self.setMinimumSize(800, 600)
        self.resize(1000, 700)

        main_layout = QVBoxLayout(self)

        # Menu Bar
        menu_bar = QMenuBar(self)
        help_menu = QMenu("Help", self)
        about_action = QAction("About", self)
        about_action.triggered.connect(self.showAboutDialog)
        help_menu.addAction(about_action)
        menu_bar.addMenu(help_menu)
        main_layout.setMenuBar(menu_bar)

        # QStackedWidget untuk menampung Explorer dan Timeline
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)

        # Widget system monitor (misalnya, CPU/GPU usage)
        self.system_monitor = SystemMonitorWidget()
        main_layout.addWidget(self.system_monitor)

        self.setLayout(main_layout)

        # Inisialisasi kedua window
        self.explorerWindow = ExplorerWindow()
        self.timelineWindow = TimelineWindow()

        # Ketika proses di explorer selesai, data dikirim ke timeline
        self.explorerWindow.processingCompleted.connect(self.onProcessingCompleted)

        self.stack.addWidget(self.explorerWindow)
        self.stack.addWidget(self.timelineWindow)

        # Mulai dengan explorer
        self.stack.setCurrentWidget(self.explorerWindow)

    def showAboutDialog(self) -> None:
        dialog = create_about_dialog(self)
        dialog.exec()

    def onProcessingCompleted(self, results: dict, metadata: dict) -> None:
        logger.info("Processing completed. Switching to Timeline view.")
        self.timelineWindow.loadData(results, metadata)
        self.stack.setCurrentWidget(self.timelineWindow)
