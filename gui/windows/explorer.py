"""
explorer.py
Defines the ExplorerWindow class for folder selection,
initiates video processing, and displays videos with thumbnails.
"""

import os
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QFileDialog,
    QSizePolicy,
    QLabel,
    QProgressBar,
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from core.metadata import get_media_metadata
from core.logger import logger
from utils.file_utils import generate_thumbnail, frames_to_hhmmss
from PySide6.QtCore import QThreadPool
from gui.components.video_list_item_widget import VideoListItemWidget
from core.video.processing import VideoProcessingWorker
from utils.motion_file_manager import load_motion_data

class ExplorerWindow(QWidget):
    processingCompleted = Signal(dict, dict)

    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Premiere Marker Generator - Explorer")
        self.live_thumbnail = live_thumbnail

        main_layout = QVBoxLayout(self)
        top_layout = QHBoxLayout()

        self.selectButton = QPushButton("Select Video Folder")
        self.selectButton.clicked.connect(self.selectFolder)
        top_layout.addWidget(self.selectButton)

        self.stopButton = QPushButton("Stop Processing")
        self.stopButton.clicked.connect(self.stopProcessing)
        top_layout.addWidget(self.stopButton)
        main_layout.addLayout(top_layout)

        progress_layout = QHBoxLayout()
        overall_label = QLabel("Overall Progress:")
        progress_layout.addWidget(overall_label)
        self.overallProgressBar = QProgressBar()
        self.overallProgressBar.setRange(0, 100)
        self.overallProgressBar.setValue(0)
        self.overallProgressBar.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Preferred
        )
        progress_layout.addWidget(self.overallProgressBar, 1)
        main_layout.addLayout(progress_layout)

        self.listWidget = QListWidget()
        self.listWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main_layout.addWidget(self.listWidget)
        self.setLayout(main_layout)

        self.video_files = []
        self.results = {}
        self.video_metadata = {}
        self.thread_pool = QThreadPool()
        self.workers = {}
        self.itemWidgets = {}
        self.progress_updates = {}

        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(500)
        self.poll_timer.timeout.connect(self.updateProgressBars)
        self.poll_timer.start()

        logger.debug("ExplorerWindow initialized and polling timer started.")

    def selectFolder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Video Folder")
        if not folder:
            return

        motion_files = [f for f in os.listdir(folder) if f.endswith("_motion.json")]
        if motion_files:
            response = QMessageBox.question(
                self,
                "Load Existing Data",
                "Found motion data file(s). Do you want to load existing data?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if response == QMessageBox.Yes:
                loaded_results = {}
                loaded_metadata = {}
                for f in os.listdir(folder):
                    if f.lower().endswith(".mp4"):
                        video_path = os.path.join(folder, f)
                        data = load_motion_data(video_path)
                        if data:
                            loaded_results[video_path] = data.get("motion_data", [])
                            loaded_metadata[video_path] = data.get("metadata", {})
                self.processingCompleted.emit(loaded_results, loaded_metadata)
                return

        files = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".mp4")]
        if not files:
            QMessageBox.warning(self, "Warning", "No .mp4 files found!")
            logger.warning("No .mp4 files found in the selected folder.")
            return

        files.sort()
        self.listWidget.clear()
        self.video_files = []
        self.results = {}
        self.video_metadata = {}
        self.workers.clear()
        self.itemWidgets.clear()
        self.progress_updates.clear()

        for f in files:
            meta = get_media_metadata(f)
            self.video_metadata[f] = meta
            self.video_files.append(f)
            duration_str = frames_to_hhmmss(meta["frame_count"], meta["frame_rate"])
            display_text = f"{os.path.basename(f)} ({duration_str})"
            thumb = generate_thumbnail(f, 120, 68, last_frame=False)
            itemWidget = VideoListItemWidget(QPixmap.fromImage(thumb), display_text)
            listItem = QListWidgetItem(self.listWidget)
            listItem.setSizeHint(itemWidget.sizeHint())
            self.listWidget.addItem(listItem)
            self.listWidget.setItemWidget(listItem, itemWidget)
            self.itemWidgets[f] = (listItem, itemWidget)
            self.progress_updates[f] = {"progress": 0, "fps": 0.0}

        for i, video in enumerate(self.video_files):
            worker = VideoProcessingWorker(
                video_path=video,
                worker_index=i,
                metadata=self.video_metadata[video],
                live_thumbnail=self.live_thumbnail,
                live_interval=5.0,
            )
            worker.signals.progress.connect(self.onWorkerProgress)
            worker.signals.finished.connect(self.onWorkerFinished)
            worker.signals.frameReady.connect(self.onFrameReady)
            self.thread_pool.start(worker)
            self.workers[video] = worker
            logger.debug(f"Started worker for video {video}.")

    def onWorkerProgress(self, video_path, progress, fps):
        if video_path in self.progress_updates:
            self.progress_updates[video_path]["progress"] = progress
            self.progress_updates[video_path]["fps"] = fps

    def onWorkerFinished(self, result):
        video_path, _ = result
        logger.debug(f"Worker finished for video: {video_path}")
        self.results[video_path] = []  # Motion data sudah disimpan
        # Setelah semua worker selesai, periksa apakah file motion data ada dan tidak kosong.
        if len(self.results) == len(self.video_files):
            self.poll_timer.stop()
            all_complete = True
            for video in self.video_files:
                data = load_motion_data(video)
                if not data or not data.get("motion_data"):
                    all_complete = False
                    logger.warning(f"Motion data for {video} not found or empty.")
                    break
            if all_complete:
                self.processingCompleted.emit(self.results, self.video_metadata)
            else:
                logger.info("Motion data incomplete. Remaining in Explorer for further action.")

    def onFrameReady(self, video_path, qimg):
        if video_path in self.itemWidgets:
            _, itemWidget = self.itemWidgets[video_path]
            pixmap = QPixmap.fromImage(qimg)
            scaled = pixmap.scaled(120, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            itemWidget.thumbnailLabel.setPixmap(scaled)

    def updateProgressBars(self):
        if not self.video_files:
            return
        total_progress = 0
        for f in self.video_files:
            prog_val = self.progress_updates[f]["progress"]
            if f in self.itemWidgets:
                _, itemWidget = self.itemWidgets[f]
                itemWidget.updateProgress(prog_val, self.progress_updates[f]["fps"])
            total_progress += prog_val
        avg_progress = total_progress / len(self.video_files)
        self.overallProgressBar.setValue(int(avg_progress))

    def stopProcessing(self) -> None:
        for video, worker in self.workers.items():
            try:
                worker.stop()
                logger.debug(f"Stop signal sent to worker for video {video}.")
            except Exception:
                logger.exception(f"Failed to stop worker for video {video}.")
        from PySide6.QtCore import QThreadPool
        pool = QThreadPool.globalInstance()
        pool.clear()
        pool.waitForDone(3000)
        logger.info("Processing stopped by user.")
        QMessageBox.information(self, "Stop", "Processing Stopped.")
