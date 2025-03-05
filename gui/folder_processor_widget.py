# folder_processor_widget.py (snippet)
import os
import cv2
import multiprocessing
import psutil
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
)
from PySide6.QtCore import QThreadPool, Signal, QSize
from PySide6.QtGui import QPixmap, QIcon
from core.video_processing_worker import VideoProcessingWorker
from core.metadata_extractor import get_video_metadata
from core.logger import logger
from typing import Dict, List, Tuple, Any

from gui.video_list_item_widget import VideoListItemWidget  # import your new custom widget

def frames_to_hhmmss(frame_count: int, frame_rate: float) -> str:
    total_seconds = int(frame_count / frame_rate) if frame_rate > 0 else 0
    hours = total_seconds // 3600
    mins = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02}:{mins:02}:{secs:02}"

def generate_thumbnail(filepath: str, thumb_width=120, thumb_height=68) -> QPixmap:
    """Grab first frame for thumbnail using OpenCV."""
    import cv2
    cap = cv2.VideoCapture(filepath)
    ret, frame = cap.read()
    cap.release()
    if ret and frame is not None:
        frame = cv2.resize(frame, (thumb_width, thumb_height), interpolation=cv2.INTER_AREA)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qimage = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qimage)
    return QPixmap()

class FolderProcessorWidget(QWidget):
    processingCompleted = Signal(dict, dict)  # (results, video_metadata)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Premiere Marker Generator")

        mainLayout = QVBoxLayout(self)
        topLayout = QHBoxLayout()

        self.selectButton = QPushButton("Select Video Folder")
        self.selectButton.clicked.connect(self.selectFolder)
        topLayout.addWidget(self.selectButton)

        self.stopButton = QPushButton("Stop Processing")
        self.stopButton.clicked.connect(self.stopProcessing)
        topLayout.addWidget(self.stopButton)

        mainLayout.addLayout(topLayout)

        overallLayout = QHBoxLayout()
        overallLabel = QLabel("Overall Progress:")
        self.overallProgressBar = QLabel("0%")
        self.overallProgressBar.setStyleSheet("QLabel { background-color: #3c3f41; padding: 5px; }")
        overallLayout.addWidget(overallLabel)
        overallLayout.addWidget(self.overallProgressBar)
        mainLayout.addLayout(overallLayout)

        self.listWidget = QListWidget()
        self.listWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        # Optionally, set a bigger icon size if you used setIcon on items:
        # self.listWidget.setIconSize(QSize(120, 68))
        mainLayout.addWidget(self.listWidget)

        self.setLayout(mainLayout)

        self.video_files: List[str] = []
        self.results: Dict[str, Any] = {}
        self.video_metadata: Dict[str, Any] = {}
        self.threadPool = QThreadPool()
        self.workers: List[VideoProcessingWorker] = []
        self.active_workers = 0

        # We'll store references to each custom widget so we can update progress
        self.itemWidgets: List[VideoListItemWidget] = []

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

            # gather metadata
            for f in files:
                meta = get_video_metadata(f)
                self.video_metadata[f] = meta

            self.video_files = files
            for video in self.video_files:
                meta = self.video_metadata[video]
                duration_str = frames_to_hhmmss(meta["frame_count"], meta["frame_rate"])
                display_text = f"{os.path.basename(video)} ({duration_str})"

                # Generate a bigger thumbnail
                pixmap = generate_thumbnail(video, 120, 68)

                # Create custom widget
                itemWidget = VideoListItemWidget(pixmap, display_text)
                self.itemWidgets.append(itemWidget)

                # Create a QListWidgetItem to hold it
                listItem = QListWidgetItem(self.listWidget)
                listItem.setSizeHint(itemWidget.sizeHint())
                self.listWidget.addItem(listItem)
                self.listWidget.setItemWidget(listItem, itemWidget)

            # Start processing
            self.active_workers = len(self.video_files)
            self.processVideos()

    def create_progress_callback(self, index: int):
        return lambda prog, fps: self.updateProgress(index, prog, fps)

    def processVideos(self) -> None:
        self.active_workers = len(self.video_files)
        self.workers = []
        max_threads = psutil.cpu_count(logical=False) or multiprocessing.cpu_count()
        self.threadPool.setMaxThreadCount(max_threads)
        logger.info(f"Starting processing {self.active_workers} videos with up to {max_threads} threads.")

        for i, video in enumerate(self.video_files):
            worker = VideoProcessingWorker(video)
            self.workers.append(worker)
            worker.signals.progress.connect(self.create_progress_callback(i))
            worker.signals.finished.connect(self.workerFinished)
            self.threadPool.start(worker)

    def updateProgress(self, index: int, progress: int, fps: float) -> None:
        # Update the custom widget for this index
        if index < len(self.itemWidgets):
            widget = self.itemWidgets[index]
            widget.updateProgress(progress, fps)

        # Update overall progress if you want
        total_progress = 0
        for w in self.itemWidgets:
            total_progress += w.progressBar.value()
        # average
        if self.itemWidgets:
            avg_progress = total_progress // len(self.itemWidgets)
        else:
            avg_progress = 0
        self.overallProgressBar.setText(f"{avg_progress}%")

    def workerFinished(self, result: Tuple[str, Any]) -> None:
        video_path, raw_data = result
        self.results[video_path] = raw_data
        self.active_workers -= 1
        logger.info(f"Worker finished for {video_path}, remaining: {self.active_workers}")
        if self.active_workers == 0:
            logger.info("All workers finished.")
            self.processingCompleted.emit(self.results, self.video_metadata)

    def stopProcessing(self) -> None:
        logger.warning("Stop Processing button clicked.")
        for worker in self.workers:
            worker.stop_flag = True
            try:
                worker.signals.progress.disconnect()
            except TypeError:
                pass

        self.threadPool.clear()
        self.overallProgressBar.setText("0%")
        self.stopButton.setText("Start Processing")
        self.stopButton.clicked.disconnect()
        self.stopButton.clicked.connect(self.startProcessing)

    def startProcessing(self) -> None:
        logger.info("Restarting processing with previously selected files.")
        self.results = {}
        self.overallProgressBar.setText("0%")
        self.stopButton.setText("Stop Processing")
        self.stopButton.clicked.disconnect()
        self.stopButton.clicked.connect(self.stopProcessing)
        self.processVideos()
