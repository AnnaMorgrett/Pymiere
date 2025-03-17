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
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QImage
from core.metadata import get_media_metadata
from core.logger import logger
from utils.file_utils import generate_thumbnail, frames_to_hhmmss
from core.video.processing_pipeline_mp import run_pipeline_process
from multiprocessing import Process, Queue
from gui.components.video_list_item_widget import VideoListItemWidget
from PySide6.QtCore import QBuffer, QIODevice, QByteArray


def bytes_to_qimage(img_bytes: bytes) -> QImage:
    """Decode PNG bytes to QImage."""
    ba = QByteArray(img_bytes)
    buf = QBuffer(ba)
    buf.open(QIODevice.ReadOnly)
    qimg = QImage()
    qimg.load(buf, "PNG")
    return qimg


class PipelineProcessWrapper:
    def __init__(self, video_path, live_thumbnail):
        self.video_path = video_path
        self.live_thumbnail = live_thumbnail
        self.queue = Queue()
        self.process = Process(
            target=run_pipeline_process, args=(video_path, live_thumbnail, self.queue)
        )
        logger.debug(f"PipelineProcessWrapper created for {video_path}")

    def start(self):
        self.process.start()
        logger.debug(f"PipelineProcessWrapper: Started process for {self.video_path}")

    def stop(self):
        self.process.terminate()
        logger.debug(
            f"PipelineProcessWrapper: Terminated process for {self.video_path}"
        )

    def join(self):
        self.process.join()
        logger.debug(f"PipelineProcessWrapper: Joined process for {self.video_path}")


class FolderProcessorWidget(QWidget):
    from PySide6.QtCore import Signal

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
        self.pipeline_processes = {}
        self.itemWidgets = {}
        self.progress_updates = {}

        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(500)  # Poll every 500ms
        self.poll_timer.timeout.connect(self.poll_updates)
        self.poll_timer.start()
        logger.debug("FolderProcessorWidget initialized.")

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
                logger.warning("No .mp4 files found in the selected folder.")
                return

            files.sort()
            self.listWidget.clear()
            self.video_files = []
            self.results = {}
            self.video_metadata = {}
            self.pipeline_processes.clear()
            self.itemWidgets.clear()
            self.progress_updates.clear()

            for f in files:
                meta = get_media_metadata(f)
                self.video_metadata[f] = meta
                self.video_files.append(f)
                duration_str = frames_to_hhmmss(meta["frame_count"], meta["frame_rate"])
                display_text = f"{os.path.basename(f)} ({duration_str})"

                thumb = generate_thumbnail(f, 120, 68, last_frame=False)
                itemWidget = VideoListItemWidget(thumb, display_text)

                listItem = QListWidgetItem(self.listWidget)
                listItem.setSizeHint(itemWidget.sizeHint())
                self.listWidget.addItem(listItem)
                self.listWidget.setItemWidget(listItem, itemWidget)

                self.itemWidgets[f] = (listItem, itemWidget)
                self.progress_updates[f] = {"progress": 0, "fps": 0.0}
                logger.debug(f"Added video file {f} to the list with metadata.")

            for video in self.video_files:
                proc_wrapper = PipelineProcessWrapper(video, self.live_thumbnail)
                self.pipeline_processes[video] = proc_wrapper
                proc_wrapper.start()
                logger.debug(f"Started pipeline process for {video}.")

    def poll_updates(self):
        for video, proc_wrapper in self.pipeline_processes.items():
            while not proc_wrapper.queue.empty():
                update = proc_wrapper.queue.get()
                if update.get("finished", False):
                    self.results[video] = update.get("motion_data", [])
                    final_thumb = generate_thumbnail(video, 120, 68, last_frame=True)
                    if video in self.itemWidgets:
                        _, itemWidget = self.itemWidgets[video]
                        itemWidget.thumbnailLabel.setPixmap(final_thumb)
                    logger.debug(f"Processing finished for video {video}.")
                else:
                    if update.get("progress") is not None:
                        self.progress_updates[video]["progress"] = update["progress"]
                        self.progress_updates[video]["fps"] = update.get("fps", 0.0)
                    if update.get("img_bytes") is not None and self.live_thumbnail:
                        qimg = bytes_to_qimage(update["img_bytes"])
                        if video in self.itemWidgets:
                            _, itemWidget = self.itemWidgets[video]
                            pixmap = QPixmap.fromImage(qimg)
                            scaled = pixmap.scaled(
                                120, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation
                            )
                            itemWidget.thumbnailLabel.setPixmap(scaled)
            if video in self.itemWidgets:
                _, itemWidget = self.itemWidgets[video]
                prog_val = self.progress_updates[video]["progress"]
                fps_val = self.progress_updates[video]["fps"]
                itemWidget.updateProgress(prog_val, fps_val)
            if self.progress_updates:
                avg_progress = sum(
                    d["progress"] for d in self.progress_updates.values()
                ) / len(self.progress_updates)
                self.overallProgressBar.setValue(int(avg_progress))
        if len(self.results) == len(self.video_files) and self.video_files:
            self.poll_timer.stop()
            self.processingCompleted.emit(self.results, self.video_metadata)
            logger.info(
                "All video processing completed. Emitting processingCompleted signal."
            )

    def stopProcessing(self) -> None:
        for video, proc_wrapper in self.pipeline_processes.items():
            proc_wrapper.stop()
            logger.debug(f"Stopped processing for video {video}.")
        self.pipeline_processes.clear()
        QMessageBox.information(self, "Stop", "Processing Stopped.")
        logger.info("Processing stopped by user.")
