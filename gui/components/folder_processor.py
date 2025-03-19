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
from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QPixmap
from core.logger import logger
from core.metadata import get_media_metadata
from utils.file_utils import generate_thumbnail, frames_to_hhmmss
from core.video.processing import VideoProcessingWorker
from PySide6.QtCore import QThreadPool

from gui.components.video_list_item_widget import VideoListItemWidget


class FolderProcessorWidget(QWidget):
    processingCompleted = Signal(dict, dict)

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
        self.overallProgressBar.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Preferred
        )
        progressLayout.addWidget(self.overallProgressBar, 1)
        mainLayout.addLayout(progressLayout)

        self.listWidget = QListWidget()
        self.listWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        mainLayout.addWidget(self.listWidget)

        self.setLayout(mainLayout)

        self.video_files = []
        self.results = {}
        self.video_metadata = {}
        self.workers = {}
        self.itemWidgets = {}
        self.progress_updates = {}
        self.thread_pool = QThreadPool()

        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(500)
        self.poll_timer.timeout.connect(self.updateProgressBars)
        self.poll_timer.start()

        logger.debug("FolderProcessorWidget initialized.")

    def selectFolder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Video Folder")
        if not folder:
            return

        # Check for existing motion.json
        motion_files = [f for f in os.listdir(folder) if f.endswith("_motion.json")]
        if motion_files:
            response = QMessageBox.question(
                self,
                "Load Existing Data",
                "Found motion data file(s). Do you want to load existing data?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if response == QMessageBox.Yes:
                # In a real app, you'd load the JSON for each .mp4, gather them into results
                # then emit the signal with (results, video_metadata).
                # For demonstration, we just do an empty emit.
                self.processingCompleted.emit({}, {})
                return

        files = [
            os.path.join(folder, f)
            for f in os.listdir(folder)
            if f.lower().endswith(".mp4")
        ]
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

        # Launch workers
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

    def onWorkerProgress(self, progress, fps):
        # We don't know which video triggered this signal directly,
        # so we might store progress in a thread-safe way, or let the worker emit the path
        # In this example, we do something minimal:
        for vid in self.progress_updates:
            if self.progress_updates[vid]["progress"] < progress:
                self.progress_updates[vid]["progress"] = progress
                self.progress_updates[vid]["fps"] = fps

    def onWorkerFinished(self, result):
        # result is (video_path, None)
        video_path, _ = result
        logger.debug(f"Worker finished for {video_path}")
        # The motion.json is already saved. If needed, we can load it again
        # or simply mark that the video is done.
        self.results[video_path] = (
            []
        )  # We don't have the data directly, but it's in the JSON

        if len(self.results) == len(self.video_files):
            self.poll_timer.stop()
            self.processingCompleted.emit(self.results, self.video_metadata)

    def onFrameReady(self, qimg):
        # This is the live thumbnail signal
        pass

    def updateProgressBars(self):
        if not self.video_files:
            return
        total_progress = 0
        for f in self.video_files:
            prog_val = self.progress_updates[f]["progress"]
            fps_val = self.progress_updates[f]["fps"]
            if f in self.itemWidgets:
                _, itemWidget = self.itemWidgets[f]
                itemWidget.updateProgress(prog_val, fps_val)
            total_progress += prog_val
        avg_progress = total_progress / len(self.video_files)
        self.overallProgressBar.setValue(int(avg_progress))

    def stopProcessing(self):
        # Stopping QThreadPool workers forcibly is not straightforward,
        # you might need a stop flag in each worker or do a custom approach
        QMessageBox.information(self, "Stop", "Processing Stopped.")
        logger.info("Processing stopped by user.")
