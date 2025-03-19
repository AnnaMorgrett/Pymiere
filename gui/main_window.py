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

        # Project menu
        file_menu = QMenu("Project", self)
        load_action = QAction("Load Project", self)
        load_action.triggered.connect(self.loadProject)
        save_action = QAction("Save Project", self)
        save_action.triggered.connect(self.saveProject)
        file_menu.addAction(load_action)
        file_menu.addAction(save_action)
        menu_bar.addMenu(file_menu)

        # Help menu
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

        # Inisialisasi ExplorerWindow & TimelineWindow
        self.explorerWindow = ExplorerWindow()
        self.timelineWindow = TimelineWindow()

        # Ketika proses di ExplorerWindow selesai, data dikirim ke TimelineWindow
        self.explorerWindow.processingCompleted.connect(self.onProcessingCompleted)

        self.stack.addWidget(self.explorerWindow)
        self.stack.addWidget(self.timelineWindow)
        self.stack.setCurrentWidget(self.explorerWindow)

        logger.debug("MainWindow initialized and Explorer window set as current.")

    def showAboutDialog(self) -> None:
        dialog = create_about_dialog(self)
        dialog.exec()

    def onProcessingCompleted(self, results: dict, metadata: dict) -> None:
        logger.info("Processing completed. Switching to Timeline view.")
        self.timelineWindow.loadData(results, metadata)
        self.stack.setCurrentWidget(self.timelineWindow)

    def loadProject(self):
        """
        Load Project menggunakan pickle dengan ekstensi *.pmp*.
        File proyek akan dimuat dari lokasi yang dipilih user.
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Project", "", "Premiere Marker Project (*.pmp);;All Files (*)"
        )
        if not file_path:
            return  # User membatalkan dialog

        try:
            with open(file_path, "rb") as f:
                data = pickle.load(f)

            # Data harus berisi "results" dan "metadata"
            results = data.get("results", {})
            metadata = data.get("metadata", {})

            self.timelineWindow.loadData(results, metadata)
            self.stack.setCurrentWidget(self.timelineWindow)

            QMessageBox.information(
                self, "Load Project", f"Project loaded from:\n{file_path}"
            )
            logger.info(f"Project loaded from {file_path}")

        except Exception as e:
            logger.exception("Error loading project file.")
            QMessageBox.critical(self, "Error", f"Failed to load project:\n{str(e)}")

    def saveProject(self):
        """
        Save Project menggunakan pickle (format biner) dengan ekstensi *.pmp*.
        File proyek akan disimpan di folder yang sama dengan video, dengan nama file sesuai
        dengan nama folder tersebut.
        """
        # Pertama, coba ambil folder dari ExplorerWindow (misalnya atribut currentFolder)
        folder = getattr(self.explorerWindow, "currentFolder", None)
        if not folder and self.explorerWindow.video_files:
            # Jika tidak ada atribut currentFolder, ambil folder dari video pertama
            folder = os.path.dirname(self.explorerWindow.video_files[0])
        if not folder:
            QMessageBox.warning(
                self, "Error", "No video folder available to save the project!"
            )
            return

        # Gunakan nama folder tersebut sebagai nama file proyek
        folder_name = os.path.basename(folder)
        file_path = os.path.join(folder, f"{folder_name}.pmp")

        try:
            # Ambil data dari timeline (processedVideos dan video_metadata)
            results = self.timelineWindow.processedVideos
            metadata = self.timelineWindow.video_metadata

            data = {"results": results, "metadata": metadata}

            with open(file_path, "wb") as f:
                pickle.dump(data, f)

            QMessageBox.information(
                self, "Save Project", f"Project saved to:\n{file_path}"
            )
            logger.info(f"Project saved to {file_path}")

        except Exception as e:
            logger.exception("Error saving project file.")
            QMessageBox.critical(self, "Error", f"Failed to save project:\n{str(e)}")
