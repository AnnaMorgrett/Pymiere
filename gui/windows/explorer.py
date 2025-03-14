import os
import cv2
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
from core.video.processing_pipeline_mp import run_pipeline_process
from multiprocessing import Process, Queue
from gui.components.video_list_item_widget import VideoListItemWidget
from PySide6.QtCore import QBuffer, QIODevice, QByteArray


def bytes_to_qimage(img_bytes: bytes):
    """Decode PNG bytes (hasil dari pipeline) menjadi QImage."""
    from PySide6.QtGui import QImage

    ba = QByteArray(img_bytes)
    buf = QBuffer(ba)
    buf.open(QIODevice.ReadOnly)
    qimg = QImage()
    qimg.load(buf, "PNG")
    return qimg


class PipelineProcessWrapper:
    """Membungkus proses multiproses pipeline (GPU decoding, motion detection)."""

    def __init__(self, video_path, live_thumbnail):
        self.video_path = video_path
        self.live_thumbnail = live_thumbnail
        self.queue = Queue()
        self.process = Process(
            target=run_pipeline_process, args=(video_path, live_thumbnail, self.queue)
        )

    def start(self):
        self.process.start()

    def stop(self):
        self.process.terminate()

    def join(self):
        self.process.join()


class ExplorerWindow(QWidget):
    """Menangani pemilihan folder, memproses video (pipeline), dan menampilkan daftar video dengan thumbnail."""

    processingCompleted = Signal(dict, dict)  # (results, metadata)

    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Premiere Marker Generator - Explorer")
        self.live_thumbnail = live_thumbnail

        mainLayout = QVBoxLayout(self)

        # Tombol Select Folder & Stop Processing
        topLayout = QHBoxLayout()
        self.selectButton = QPushButton("Select Video Folder")
        self.selectButton.clicked.connect(self.selectFolder)
        topLayout.addWidget(self.selectButton)

        self.stopButton = QPushButton("Stop Processing")
        self.stopButton.clicked.connect(self.stopProcessing)
        topLayout.addWidget(self.stopButton)
        mainLayout.addLayout(topLayout)

        # Progress Bar Overall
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

        # List Widget untuk menampilkan video
        self.listWidget = QListWidget()
        self.listWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        mainLayout.addWidget(self.listWidget)

        self.setLayout(mainLayout)

        # Variabel penyimpanan
        self.video_files = []
        self.results = {}
        self.video_metadata = {}
        self.pipeline_processes = {}
        self.itemWidgets = {}
        self.progress_updates = {}

        # Timer untuk polling update dari proses pipeline
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(500)  # setiap 500 ms
        self.poll_timer.timeout.connect(self.poll_updates)
        self.poll_timer.start()

    def selectFolder(self) -> None:
        """Memilih folder berisi video, memulai pipeline pemrosesan setiap video."""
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
            self.pipeline_processes.clear()
            self.itemWidgets.clear()
            self.progress_updates.clear()

            # Baca metadata dan tambahkan ke listWidget
            for f in files:
                meta = get_media_metadata(f)
                self.video_metadata[f] = meta
                self.video_files.append(f)
                duration_str = frames_to_hhmmss(meta["frame_count"], meta["frame_rate"])
                display_text = f"{os.path.basename(f)} ({duration_str})"

                # Buat thumbnail awal
                thumb = generate_thumbnail(f, 120, 68, last_frame=False)
                itemWidget = VideoListItemWidget(thumb, display_text)

                listItem = QListWidgetItem(self.listWidget)
                listItem.setSizeHint(itemWidget.sizeHint())
                self.listWidget.addItem(listItem)
                self.listWidget.setItemWidget(listItem, itemWidget)

                self.itemWidgets[f] = (listItem, itemWidget)
                self.progress_updates[f] = {"progress": 0, "fps": 0.0}

            # Mulai pipeline process untuk tiap video
            for video in self.video_files:
                proc_wrapper = PipelineProcessWrapper(video, self.live_thumbnail)
                self.pipeline_processes[video] = proc_wrapper
                proc_wrapper.start()

    def poll_updates(self):
        """Memeriksa antrean queue dari proses pipeline, memperbarui progress dan thumbnail."""
        for video, proc_wrapper in self.pipeline_processes.items():
            while not proc_wrapper.queue.empty():
                update = proc_wrapper.queue.get()
                if update.get("finished", False):
                    # Proses video selesai, simpan data motion
                    self.results[video] = update.get("motion_data", [])
                    # Tampilkan thumbnail final (frame terakhir, misalnya)
                    final_thumb = generate_thumbnail(video, 120, 68, last_frame=True)
                    if video in self.itemWidgets:
                        _, itemWidget = self.itemWidgets[video]
                        itemWidget.thumbnailLabel.setPixmap(final_thumb)
                else:
                    # Update progress & fps
                    if update.get("progress") is not None:
                        self.progress_updates[video]["progress"] = update["progress"]
                        self.progress_updates[video]["fps"] = update.get("fps", 0.0)
                    # Live thumbnail (jika diaktifkan) => update frame
                    if update.get("img_bytes") is not None and self.live_thumbnail:
                        qimg = bytes_to_qimage(update["img_bytes"])
                        pixmap = QPixmap.fromImage(qimg)
                        scaled = pixmap.scaled(
                            120, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation
                        )
                        if video in self.itemWidgets:
                            _, itemWidget = self.itemWidgets[video]
                            itemWidget.thumbnailLabel.setPixmap(scaled)

            # Update progress bar
            if video in self.itemWidgets:
                _, itemWidget = self.itemWidgets[video]
                prog_val = self.progress_updates[video]["progress"]
                fps_val = self.progress_updates[video]["fps"]
                itemWidget.updateProgress(prog_val, fps_val)

            # Hitung overall progress
            if self.progress_updates:
                avg_progress = sum(
                    d["progress"] for d in self.progress_updates.values()
                ) / len(self.progress_updates)
                self.overallProgressBar.setValue(int(avg_progress))

        # Jika semua video sudah selesai diproses, hentikan polling dan emit sinyal
        if len(self.results) == len(self.video_files) and self.video_files:
            self.poll_timer.stop()
            self.processingCompleted.emit(self.results, self.video_metadata)

    def stopProcessing(self) -> None:
        """Menghentikan semua proses pipeline."""
        for video, proc_wrapper in self.pipeline_processes.items():
            proc_wrapper.stop()
        self.pipeline_processes.clear()
        QMessageBox.information(self, "Stop", "Processing Stopped.")
