"""
timeline.py
This module defines the TimelineWindow class, which displays a playlist of processed videos,
provides video inspection via two players (QMediaPlayer and OpenCV), and allows XML marker generation.
"""

import os
import cv2
import sys
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QListWidget,
    QSlider,
    QLabel,
    QPushButton,
    QMessageBox,
    QTabWidget,
)
from PySide6.QtCore import Qt, Slot, QUrl
from core.logger import logger
from core.xml.generator import create_timeline_xml, prettify
from utils.motion_file_manager import load_motion_data
from utils.file_utils import generate_thumbnail
from gui.components.video_inspector import QMediaVideoInspector, OpenCVVideoInspector
from gui.components.video_playlist import VideoPlaylist


class TimelineWindow(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Premiere Marker Generator - Timeline")

        exe_path = os.path.abspath(sys.executable).replace("\\", "/")
        logger.debug(f"[TimelineWindow] __init__ in {exe_path}")
        logger.debug(f"[TimelineWindow] cv2 version: {cv2.__version__}")

        main_layout = QHBoxLayout(self)

        # Left panel: QListWidget to display the video playlist
        self.playlistWidget = QListWidget()
        self.playlistWidget.itemClicked.connect(self.onPlaylistItemClicked)
        main_layout.addWidget(self.playlistWidget, 1)

        # Right panel: QTabWidget for dual video inspectors
        rightLayout = QVBoxLayout()
        self.tabWidget = QTabWidget(self)
        self.qmediaInspector = QMediaVideoInspector(live_thumbnail=True)
        self.opencvInspector = OpenCVVideoInspector()
        self.tabWidget.addTab(self.qmediaInspector, "QMedia Player")
        self.tabWidget.addTab(self.opencvInspector, "OpenCV Player")
        rightLayout.addWidget(self.tabWidget, 5)

        # Additional controls: Previous/Next buttons, threshold slider, and XML generation button
        controlsLayout = QHBoxLayout()
        self.prevButton = QPushButton("Previous")
        self.prevButton.clicked.connect(self.playlistPrevious)
        controlsLayout.addWidget(self.prevButton)

        self.nextButton = QPushButton("Next")
        self.nextButton.clicked.connect(self.playlistNext)
        controlsLayout.addWidget(self.nextButton)

        self.thresholdLabel = QLabel("Threshold: 10")
        self.thresholdSlider = QSlider(Qt.Horizontal)
        self.thresholdSlider.setRange(0, 50)
        self.thresholdSlider.setValue(10)
        self.thresholdSlider.valueChanged.connect(self.onThresholdChanged)
        controlsLayout.addWidget(self.thresholdLabel)
        controlsLayout.addWidget(self.thresholdSlider)

        self.xmlButton = QPushButton("Generate XML Markers")
        self.xmlButton.clicked.connect(self.generateXML)
        controlsLayout.addWidget(self.xmlButton)

        rightLayout.addLayout(controlsLayout)
        main_layout.addLayout(rightLayout, 3)
        self.setLayout(main_layout)

        # Dictionaries to store processed video data and metadata
        self.processedVideos = {}  # video_path -> raw motion data
        self.video_metadata = {}  # video_path -> metadata

        # Initialize a video playlist
        self.playlist = VideoPlaylist()
        self.playlist.currentVideoChanged.connect(self.loadVideoFromPlaylist)

        self.threshold_value = 10
        logger.debug("TimelineWindow initialized.")

    def loadData(self, results: dict, metadata: dict) -> None:
        """
        Loads processed video data and metadata into the timeline view,
        initializes the playlist, and loads the first video.
        """
        logger.info("Loading data into TimelineWindow.")
        normalized_keys = [
            os.path.abspath(key).replace("\\", "/") for key in results.keys()
        ]
        logger.debug(f"[TimelineWindow] loadData: results keys = {normalized_keys}")
        self.processedVideos = results
        self.video_metadata = metadata

        sorted_videos = sorted(
            results.keys(), key=lambda p: os.path.abspath(p).replace("\\", "/")
        )
        self.playlist.setVideos(sorted_videos)

        self.playlistWidget.clear()
        for vp in sorted_videos:
            normalized_vp = os.path.abspath(vp).replace("\\", "/")
            logger.debug(f"[TimelineWindow] Adding item: {normalized_vp}")
            self.playlistWidget.addItem(os.path.basename(normalized_vp))

        if sorted_videos:
            first_video = sorted_videos[0]
            normalized_first = os.path.abspath(first_video).replace("\\", "/")
            logger.debug(f"[TimelineWindow] First video: {normalized_first}")
            meta = self.video_metadata.get(first_video, {})
            raw_data = self.processedVideos[first_video]

            self.qmediaInspector.loadVideoFile(first_video, raw_data, metadata=meta)
            self.opencvInspector.loadVideoFile(first_video)
            self.qmediaInspector.setThreshold(self.threshold_value)
            self.playlistWidget.setCurrentRow(0)
        else:
            logger.debug("[TimelineWindow] No videos found in loadData.")

    @Slot(str, int)
    def loadVideoFromPlaylist(self, video_path: str, index: int):
        """
        Loads the selected video from the playlist into both video inspectors.
        """
        fixed_video = os.path.abspath(video_path).replace("\\", "/")
        logger.debug(
            f"[TimelineWindow] loadVideoFromPlaylist: {fixed_video}, index = {index}"
        )
        meta = self.video_metadata.get(video_path, {})
        raw_data = self.processedVideos.get(video_path, None)
        self.qmediaInspector.loadVideoFile(video_path, raw_data, metadata=meta)
        self.opencvInspector.loadVideoFile(video_path)
        self.qmediaInspector.setThreshold(self.threshold_value)
        self.playlistWidget.setCurrentRow(index)

    def onPlaylistItemClicked(self, item) -> None:
        """
        Handles clicks on items in the playlist widget, setting the current video.
        """
        text = item.text()
        logger.debug(f"[TimelineWindow] onPlaylistItemClicked: {text}")
        videos = self.playlist.getVideos()
        for idx, vp in enumerate(videos):
            if os.path.basename(vp) == text:
                logger.debug(f"[TimelineWindow] Setting current index to {idx}")
                self.playlist.setCurrentIndex(idx)
                break

    def playlistNext(self):
        """
        Advances to the next video in the playlist.
        """
        logger.debug("[TimelineWindow] playlistNext() called.")
        self.playlist.nextVideo()

    def playlistPrevious(self):
        """
        Moves to the previous video in the playlist.
        """
        logger.debug("[TimelineWindow] playlistPrevious() called.")
        self.playlist.previousVideo()

    def onThresholdChanged(self, val: int) -> None:
        """
        Updates the threshold value for motion detection and updates the corresponding label.
        """
        self.threshold_value = val
        self.thresholdLabel.setText(f"Threshold: {val}")
        logger.debug(f"[TimelineWindow] Threshold changed to {val}")
        self.qmediaInspector.setThreshold(val)

    def generateXML(self) -> None:
        """
        Generates an XML file containing marker data based on motion detection results.
        Only videos with sufficient motion (based on the threshold) are included.
        """
        if not self.processedVideos:
            QMessageBox.information(self, "No videos", "No videos processed.")
            logger.info("XML generation aborted: no videos processed.")
            return

        logger.debug("[TimelineWindow] generateXML() started.")
        threshold = self.threshold_value
        video_files = []
        metadata_list = []
        all_markers = []
        timeline_offset = 0

        meta_dict = self.video_metadata
        sorted_paths = sorted(self.processedVideos.keys())
        for video_path in sorted_paths:
            abs_video = os.path.abspath(video_path)
            video_files.append(abs_video)
            meta = meta_dict[video_path]

            # Load motion data from file; if not available, use processed data
            motion_dict = load_motion_data(video_path)
            if not motion_dict:
                raw_data = self.processedVideos[video_path]
                if raw_data is None:
                    raw_data = []
                motion_dict = {f: (dx, dy) for (f, dx, dy) in raw_data}

            # Select frames where motion exceeds the threshold
            markers = [
                f
                for f, (dx, dy) in motion_dict.items()
                if abs(dx) > threshold or abs(dy) > threshold
            ]
            # Offset markers by timeline duration of previous videos
            markers_offset = [m + timeline_offset for m in markers]
            all_markers.extend(markers_offset)

            timeline_offset += meta["frame_count"]
            metadata_list.append(meta)
            logger.debug(f"Processed video {video_path}: {len(markers)} markers found.")

        if sorted_paths:
            sample_video = sorted_paths[0]
            timeline_name = os.path.basename(
                os.path.dirname(os.path.abspath(sample_video))
            )
        else:
            timeline_name = "Untitled"

        xmeml = create_timeline_xml(
            video_files, metadata_list, timeline_name, markers=all_markers
        )
        xml_str = prettify(xmeml)
        doctype = "<!DOCTYPE xmeml>"
        final_xml = xml_str.replace(
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<?xml version="1.0" encoding="UTF-8"?>\n' + doctype,
            1,
        )
        if sorted_paths:
            output_file = os.path.join(
                os.path.dirname(os.path.abspath(sample_video)),
                f"{timeline_name}_markers.xml",
            )
        else:
            output_file = os.path.join(os.getcwd(), "untitled_markers.xml")

        with open(output_file, "w", encoding="UTF-8") as f:
            f.write(final_xml)

        QMessageBox.information(
            self, "XML Generated", f"XML file '{output_file}' generated successfully!"
        )
        logger.info(f"XML generated: {output_file}")
