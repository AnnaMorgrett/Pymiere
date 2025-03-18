"""
timeline.py
Defines the TimelineWindow class that displays a video playlist,
provides dual video inspection (using QMediaPlayer and OpenCV),
and allows generation of XML markers.
"""

import os
import cv2
import sys
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QSlider, QLabel,
    QPushButton, QMessageBox, QTabWidget
)
from PySide6.QtCore import Qt, Slot
from core.logger import logger
from core.xml.wrapper import prettify
from core.xml.generator import create_timeline_xml
from core.xml.marker import create_marker
from utils.motion_file_manager import load_motion_data
from gui.components.video_inspector import VideoInspector
from gui.components.video_playlist import VideoPlaylist

class TimelineWindow(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Premiere Marker Generator - Timeline")

        main_layout = QHBoxLayout(self)

        # Playlist widget di sisi kiri
        self.playlistWidget = QListWidget()
        self.playlistWidget.itemClicked.connect(self.onPlaylistItemClicked)
        main_layout.addWidget(self.playlistWidget, 1)

        # Bagian kanan: tab video inspector + kontrol
        right_layout = QVBoxLayout()

        self.tabWidget = QTabWidget(self)
        self.videoInspector = VideoInspector()
        self.tabWidget.addTab(self.videoInspector, "Video Inspector")
        right_layout.addWidget(self.tabWidget, 5)

        controls_layout = QHBoxLayout()

        self.prevButton = QPushButton("Previous")
        self.prevButton.clicked.connect(self.playlistPrevious)
        controls_layout.addWidget(self.prevButton)

        self.nextButton = QPushButton("Next")
        self.nextButton.clicked.connect(self.playlistNext)
        controls_layout.addWidget(self.nextButton)

        self.thresholdLabel = QLabel("Threshold: 10")
        self.thresholdSlider = QSlider(Qt.Horizontal)
        self.thresholdSlider.setRange(0, 50)
        self.thresholdSlider.setValue(10)
        self.thresholdSlider.valueChanged.connect(self.onThresholdChanged)
        controls_layout.addWidget(self.thresholdLabel)
        controls_layout.addWidget(self.thresholdSlider)

        self.xmlButton = QPushButton("Generate XML Markers")
        self.xmlButton.clicked.connect(self.generateXML)
        controls_layout.addWidget(self.xmlButton)

        right_layout.addLayout(controls_layout)
        main_layout.addLayout(right_layout, 3)
        self.setLayout(main_layout)

        # Dictionary: video_path -> list of (frame_idx, dx, dy)
        self.processedVideos = {}
        # Dictionary: video_path -> metadata dict (frame_rate, frame_count, dsb.)
        self.video_metadata = {}

        # Playlist untuk navigasi
        self.playlist = VideoPlaylist()
        self.playlist.currentVideoChanged.connect(self.loadVideoFromPlaylist)

        self.threshold_value = 10
        logger.debug("TimelineWindow initialized.")

    def loadData(self, results: dict, metadata: dict):
        """
        Dipanggil saat ExplorerWindow memanggil self.processingCompleted.emit(...)
        results: { video_path: [(frame_idx, dx, dy), ...], ... }
        metadata: { video_path: {...} }
        """
        self.processedVideos = results
        self.video_metadata = metadata

        # Update playlist
        self.playlist.setVideos(list(results.keys()))
        self.playlistWidget.clear()
        for video in self.playlist.videos:
            self.playlistWidget.addItem(os.path.basename(video))

    def onPlaylistItemClicked(self, item):
        """
        Ketika user klik di daftar video, cari path-nya lalu panggil currentVideoChanged
        """
        video_path = None
        for path in self.playlist.videos:
            if os.path.basename(path) == item.text():
                video_path = path
                break
        if video_path:
            idx = self.playlist.videos.index(video_path)
            self.playlist.currentIndex = idx
            self.playlist.currentVideoChanged.emit(video_path, idx)

    def loadVideoFromPlaylist(self, video_path: str, index: int):
        """
        Dipanggil saat playlist.currentVideoChanged.emit(...) 
        -> Muat video di QMediaVideoInspector & OpenCVVideoInspector
        """
        logger.debug(f"Loading video from playlist: {video_path}")
        if not video_path:
            return
        meta = self.video_metadata.get(video_path, {})
        # Muat di QMediaVideoInspector
        self.videoInspector.qmediaInspector.loadVideoFile(video_path, metadata=meta)
        # Muat di OpenCVVideoInspector
        self.videoInspector.opencvInspector.loadVideoFile(video_path)

    def playlistPrevious(self):
        self.playlist.currentIndex -= 1
        if self.playlist.currentIndex < 0:
            self.playlist.currentIndex = len(self.playlist.videos) - 1
        video = self.playlist.getCurrentVideo()
        self.playlist.currentVideoChanged.emit(video, self.playlist.currentIndex)

    def playlistNext(self):
        self.playlist.nextVideo()

    def onThresholdChanged(self, value: int):
        self.threshold_value = value
        self.thresholdLabel.setText(f"Threshold: {value}")
        logger.debug(f"Threshold changed to: {value}")

    def generateXML(self):
        if not self.processedVideos:
            QMessageBox.warning(self, "Error", "No processed video data found! Cannot generate XML.")
            return

        timeline_name = "Generated Timeline"
        video_files = list(self.processedVideos.keys())
        metadata_list = [self.video_metadata[v] for v in video_files]

        # Buat list marker dari motion data
        all_markers = []
        for video in video_files:
            motion_list = self.processedVideos[video]  # [(frame_idx, dx, dy), ...]
            for (frame_idx, dx, dy) in motion_list:
                comment = f"dx={dx:.2f}, dy={dy:.2f}"
                name = "MotionMarker"
                marker_elem = create_marker(frame_idx, comment, name, "-1")
                all_markers.append(marker_elem)

        xml_elem = create_timeline_xml(video_files, metadata_list, timeline_name, markers=all_markers)
        xml_string = prettify(xml_elem)

        # Anda bisa menyimpan xml_string ke file di sini jika mau:
        # with open("exported_timeline.xml", "w", encoding="utf-8") as f:
        #     f.write(xml_string)

        # Tampilkan dialog singkat tanpa menampilkan XML
        QMessageBox.information(self, "XML Markers", "XML Markers generated successfully!")
        logger.debug("XML Markers generated.")
