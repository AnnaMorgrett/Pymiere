import os
import cv2
import multiprocessing
import psutil
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QListWidgetItem, QMessageBox, QFileDialog, QSizePolicy, QLabel, QProgressBar
)
from PySide6.QtCore import QThreadPool, Signal, Qt
from PySide6.QtGui import QPixmap, QImage
from core.video.processing import VideoProcessingWorker
from core.video.metadata import get_video_metadata
from core.logger import logger
from .video_list_item_widget import VideoListItemWidget
from utils.file_utils import generate_thumbnail, frames_to_hhmmss

class FolderProcessorWidget(QWidget):
    processingCompleted = Signal(dict, dict)  # (results, video_metadata)

    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Premiere Marker Generator")

        self.live_thumbnail = live_thumbnail

        mainLayout = QVBoxLayout(self)

        topLayout = QHBoxLayout()
        self.selectButton = QPushButton("Select Video Folder")
        self.selectButton.clicked.connect(self.selectFolder)
        topLayout.addWidget(self.selectButton)

        self.stopButton = QPushButton("Stop Processing")
        self.stopButton.clicked.connect(self.stopProcessing)
        topLayout.addWidget(self.stopButton)
        mainLayout.addLayout(topLayout)

        progressLayout = QHBoxLayout()
        overallLabel = QLabel("Overall Progress:")
        progressLayout.addWidget(overallLabel)
        self.overallProgressBar = QProgressBar()
        self.overallProgressBar.setRange(0, 100)
        self.overallProgressBar.setValue(0)
        self.overallProgressBar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        progressLayout.addWidget(self.overallProgressBar, 1)
        mainLayout.addLayout(progressLayout)

        self.listWidget = QListWidget()
        self.listWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        mainLayout.addWidget(self.listWidget)

        self.setLayout(mainLayout)

        self.video_files = []
        self.results = {}
        self.video_metadata = {}
        self.threadPool = QThreadPool()
        self.workers = []
        self.active_workers = 0
        self.itemWidgets = []

    def selectFolder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Video Folder")
        if folder:
            files = [
                os.path.join(folder, f)
                for f in os.listdir(folder)
                if f.lower().endswith(".mp4")
            ]
            if not files:
                QMessageBox.warning(self, "Warning", "No .mp4 files found!")
                return

            files.sort()
            self.listWidget.clear()
            self.video_files = []
            self.results = {}
            self.video_metadata = {}
            self.itemWidgets = []

            # Ekstrak metadata untuk setiap file
            for f in files:
                meta = get_video_metadata(f)
                self.video_metadata[f] = meta
                self.video_files.append(f)

            # Generate thumbnail untuk playlist
            for video in self.video_files:
                meta = self.video_metadata[video]
                duration_str = frames_to_hhmmss(meta["frame_count"], meta["frame_rate"])
                display_text = f"{os.path.basename(video)} ({duration_str})"

                pixmap = generate_thumbnail(video, 120, 68, last_frame=False)
                itemWidget = VideoListItemWidget(pixmap, display_text)
                self.itemWidgets.append(itemWidget)

                listItem = QListWidgetItem(self.listWidget)
                listItem.setSizeHint(itemWidget.sizeHint())
                self.listWidget.addItem(listItem)
                self.listWidget.setItemWidget(listItem, itemWidget)

            self.active_workers = len(self.video_files)
            self.processVideos()

    def create_progress_callback(self, index: int):
        return lambda prog, fps: self.updateProgress(index, prog, fps)

    def processVideos(self) -> None:
        self.active_workers = len(self.video_files)
        self.workers = []
        max_threads = psutil.cpu_count(logical=False) or multiprocessing.cpu_count()
        self.threadPool.setMaxThreadCount(max_threads)
        logger.info(f"Starting processing of {self.active_workers} videos with up to {max_threads} threads.")

        for i, video in enumerate(self.video_files):
            worker = VideoProcessingWorker(video, i)
            self.workers.append(worker)

            worker.signals.progress.connect(self.create_progress_callback(i))
            worker.signals.finished.connect(self.workerFinished)

            # Hanya hubungkan sinyal frameReady jika live_thumbnail == True
            if self.live_thumbnail:
                worker.signals.frameReady.connect(lambda img, idx=i: self.onFrameReady(idx, img))

            self.threadPool.start(worker)

    def onFrameReady(self, index: int, image: QImage):
        if 0 <= index < len(self.itemWidgets):
            pixmap = QPixmap.fromImage(image)
            scaled = pixmap.scaled(120, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.itemWidgets[index].thumbnailLabel.setPixmap(scaled)

    def updateProgress(self, index: int, progress: int, fps: float) -> None:
        if 0 <= index < len(self.itemWidgets):
            widget = self.itemWidgets[index]
            widget.updateProgress(progress, fps)
        total = sum(w.progressBar.value() for w in self.itemWidgets)
        avg = total // len(self.itemWidgets) if self.itemWidgets else 0
        self.overallProgressBar.setValue(avg)

    def workerFinished(self, result):
        video_path, raw_data = result
        if raw_data is None:
            raw_data = []
        self.results[video_path] = raw_data
        self.active_workers -= 1

        # Generate final thumbnail (last frame) only if live_thumbnail is True
        if self.live_thumbnail:
            new_pixmap = generate_thumbnail(video_path, 120, 68, last_frame=True)
            if video_path in self.video_files:
                idx = self.video_files.index(video_path)
                if 0 <= idx < len(self.itemWidgets):
                    self.itemWidgets[idx].thumbnailLabel.setPixmap(new_pixmap)

        if self.active_workers == 0:
            self.processingCompleted.emit(self.results, self.video_metadata)

    def stopProcessing(self) -> None:
        for worker in self.workers:
            worker.stop_flag = True
            try:
                worker.signals.progress.disconnect()
            except Exception:
                pass
        self.threadPool.clear()
        self.overallProgressBar.setValue(0)
        self.stopButton.setText("Start Processing")
        self.stopButton.clicked.disconnect()
        self.stopButton.clicked.connect(self.startProcessing)

    def startProcessing(self) -> None:
        self.results = {}
        self.overallProgressBar.setValue(0)
        self.stopButton.setText("Stop Processing")
        self.stopButton.clicked.disconnect()
        self.stopButton.clicked.connect(self.stopProcessing)
        self.processVideos()
