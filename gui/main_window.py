import os
import pickle
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QStackedWidget,
    QMenuBar,
    QMenu,
    QMessageBox,
    QFileDialog,
)
from PySide6.QtGui import QAction
from PySide6.QtCore import QThreadPool, QCoreApplication
from core.logger import logger
from gui.windows.explorer import ExplorerWindow
from gui.windows.timeline import TimelineWindow
from gui.components.system_monitor_widget import SystemMonitorWidget
from gui.components.about_dialog import create_about_dialog
from utils.motion_file_manager import load_motion_data

class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("mainWindow")
        self.setWindowTitle("Premiere Marker Generator")
        self.setMinimumSize(800, 600)
        self.resize(1000, 700)

        main_layout = QVBoxLayout(self)
        menu_bar = QMenuBar(self)
        file_menu = QMenu("Project", self)
        load_action = QAction("Load Project", self)
        load_action.triggered.connect(self.loadProject)
        save_action = QAction("Save Project", self)
        save_action.triggered.connect(self.saveProject)
        file_menu.addAction(load_action)
        file_menu.addAction(save_action)
        menu_bar.addMenu(file_menu)
        help_menu = QMenu("Help", self)
        about_action = QAction("About", self)
        about_action.triggered.connect(self.showAboutDialog)
        help_menu.addAction(about_action)
        menu_bar.addMenu(help_menu)
        main_layout.setMenuBar(menu_bar)

        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)
        self.system_monitor = SystemMonitorWidget()
        main_layout.addWidget(self.system_monitor)
        self.setLayout(main_layout)

        self.explorerWindow = ExplorerWindow()
        self.timelineWindow = TimelineWindow()
        # ExplorerWindow tetap aktif untuk restart/ganti folder
        self.explorerWindow.processingCompleted.connect(self.onProcessingCompleted)
        self.stack.addWidget(self.explorerWindow)
        self.stack.addWidget(self.timelineWindow)
        self.stack.setCurrentWidget(self.explorerWindow)
        logger.debug("MainWindow initialized and Explorer window set as current.")

    def showAboutDialog(self) -> None:
        dialog = create_about_dialog(self)
        dialog.exec()

    def onProcessingCompleted(self, results: dict, metadata: dict) -> None:
        logger.info("Processing completed. Checking motion data before switching to Timeline.")
        all_complete = True
        for video in self.explorerWindow.video_files:
            data = load_motion_data(video)
            # Ubah pengecekan: jika file motion data tidak kosong, anggap sudah lengkap.
            if not data or not data.get("motion_data"):
                all_complete = False
                logger.warning(f"Motion data for {video} not found or empty.")
                break
        if all_complete:
            logger.info("All motion data complete. Switching to Timeline view.")
            self.timelineWindow.loadData(results, metadata)
            self.stack.setCurrentWidget(self.timelineWindow)
        else:
            logger.info("Motion data incomplete. Remaining in Explorer for further action.")

    def loadProject(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Project", "", "Premiere Marker Project (*.pmp);;All Files (*)"
        )
        if not file_path:
            return
        try:
            with open(file_path, "rb") as f:
                data = pickle.load(f)
            results = data.get("results", {})
            metadata = data.get("metadata", {})
            self.timelineWindow.loadData(results, metadata)
            self.stack.setCurrentWidget(self.timelineWindow)
            QMessageBox.information(self, "Load Project", f"Project loaded from:\n{file_path}")
            logger.info(f"Project loaded from {file_path}")
        except Exception as e:
            logger.exception("Error loading project file.")
            QMessageBox.critical(self, "Error", f"Failed to load project:\n{str(e)}")

    def saveProject(self):
        folder = getattr(self.explorerWindow, "currentFolder", None)
        if not folder and self.explorerWindow.video_files:
            folder = os.path.dirname(self.explorerWindow.video_files[0])
        if not folder:
            QMessageBox.warning(self, "Error", "No video folder available to save the project!")
            return
        folder_name = os.path.basename(folder)
        file_path = os.path.join(folder, f"{folder_name}.pmp")
        try:
            results = self.timelineWindow.processedVideos
            metadata = self.timelineWindow.video_metadata
            data = {"results": results, "metadata": metadata}
            with open(file_path, "wb") as f:
                pickle.dump(data, f)
            QMessageBox.information(self, "Save Project", f"Project saved to:\n{file_path}")
            logger.info(f"Project saved to {file_path}")
        except Exception as e:
            logger.exception("Error saving project file.")
            QMessageBox.critical(self, "Error", f"Failed to save project:\n{str(e)}")

    def closeEvent(self, event):
        if hasattr(self, 'explorerWindow') and hasattr(self.explorerWindow, 'stopProcessing'):
            logger.debug("MainWindow closeEvent: Stopping Explorer processing.")
            self.explorerWindow.stopProcessing()
        pool = QThreadPool.globalInstance()
        pool.clear()
        pool.waitForDone(3000)
        logger.debug("QThreadPool cleared and waited for done.")
        QCoreApplication.quit()
        event.accept()
