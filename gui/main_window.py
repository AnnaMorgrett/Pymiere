import os
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QStackedWidget,
    QListWidget,
    QHBoxLayout,
    QSlider,
    QLabel,
    QPushButton,
    QMessageBox,
    QMenuBar,
    QMenu
)
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt
from gui.folder_processor_widget import FolderProcessorWidget
from gui.video_inspector_widget import VideoInspector
from gui.system_monitor_widget import SystemMonitorWidget
from gui.about_dialog import AboutDialog
from core.xml_generator import create_timeline_xml, prettify
from core.logger import logger
from typing import Dict, Any

class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("mainWindow")
        self.setWindowTitle("Premiere Marker Generator")
        self.resize(1000, 700)

        main_layout = QVBoxLayout()

        # Add a menu bar with a Help menu
        menu_bar = QMenuBar(self)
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

        # Page 1: Folder Processor
        self.folderProcessor = FolderProcessorWidget()
        self.folderProcessor.processingCompleted.connect(self.onProcessingCompleted)
        self.stack.addWidget(self.folderProcessor)

        # Page 2: Inspector
        self.inspectorPage = QWidget()
        inspectorLayout = QHBoxLayout()

        self.videoListWidget = QListWidget()
        self.videoListWidget.itemClicked.connect(self.loadVideoInInspector)
        inspectorLayout.addWidget(self.videoListWidget, 1)

        rightLayout = QVBoxLayout()
        self.videoInspector = VideoInspector()
        rightLayout.addWidget(self.videoInspector, 5)

        thresholdLayout = QHBoxLayout()
        self.thresholdLabel = QLabel("Threshold: 10")
        self.thresholdSlider = QSlider(Qt.Horizontal)
        self.thresholdSlider.setRange(0, 50)
        self.thresholdSlider.setValue(10)
        self.thresholdSlider.valueChanged.connect(self.onThresholdChanged)
        thresholdLayout.addWidget(self.thresholdLabel)
        thresholdLayout.addWidget(self.thresholdSlider)
        rightLayout.addLayout(thresholdLayout)

        self.xmlButton = QPushButton("Generate XML Markers")
        self.xmlButton.clicked.connect(self.generateXML)
        rightLayout.addWidget(self.xmlButton)

        inspectorLayout.addLayout(rightLayout, 3)
        self.inspectorPage.setLayout(inspectorLayout)
        self.stack.addWidget(self.inspectorPage)

        self.processedVideos: Dict[str, Any] = {}
        self.video_metadata: Dict[str, Any] = {}
        self.threshold_value = 10

    def showAboutDialog(self) -> None:
        """Show the About dialog containing LGPL license and component info."""
        dialog = AboutDialog(self)
        dialog.exec()

    def onProcessingCompleted(self, results: Dict[str, Any], metadata: Dict[str, Any]) -> None:
        logger.info("Processing completed for all videos.")
        self.processedVideos = results
        self.video_metadata = metadata
        self.videoListWidget.clear()

        sorted_videos = sorted(results.keys())
        for vp in sorted_videos:
            self.videoListWidget.addItem(os.path.basename(vp))

        self.stack.setCurrentWidget(self.inspectorPage)

        if sorted_videos:
            first_video = sorted_videos[0]
            self.videoInspector.loadVideoFile(first_video, self.processedVideos[first_video])
            self.videoInspector.setThreshold(self.threshold_value)
            self.videoListWidget.setCurrentRow(0)

    def loadVideoInInspector(self, item) -> None:
        if self.videoInspector.isPlaying:
            self.videoInspector.pauseVideo()

        video_name = item.text()
        video_path = None
        for vp in self.processedVideos:
            if os.path.basename(vp) == video_name:
                video_path = vp
                break

        if video_path:
            logger.debug(f"Loading video in inspector: {video_path}")
            self.videoInspector.loadVideoFile(video_path, self.processedVideos[video_path])
            self.videoInspector.setThreshold(self.threshold_value)

    def onThresholdChanged(self, val: int) -> None:
        self.threshold_value = val
        self.thresholdLabel.setText(f"Threshold: {val}")
        logger.debug(f"Threshold changed to {val}")
        self.videoInspector.setThreshold(val)

    def generateXML(self) -> None:
        if not self.processedVideos:
            QMessageBox.warning(self, "No videos", "No videos processed.")
            return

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

            raw_data = self.processedVideos[video_path]
            markers = [f for (f, dx, dy) in raw_data if abs(dx) > threshold or abs(dy) > threshold]
            markers_offset = [m + timeline_offset for m in markers]
            all_markers.extend(markers_offset)
            timeline_offset += meta["frame_count"]

            metadata_list.append(meta)

        sample_video = sorted_paths[0]
        timeline_name = os.path.basename(os.path.dirname(os.path.abspath(sample_video)))

        xmeml = create_timeline_xml(video_files, metadata_list, timeline_name, markers=all_markers)
        xml_str = prettify(xmeml)
        doctype = "<!DOCTYPE xmeml>"
        final_xml = xml_str.replace('<?xml version="1.0" encoding="UTF-8"?>',
                                     '<?xml version="1.0" encoding="UTF-8"?>\n' + doctype,
                                     1)

        output_file = os.path.join(os.path.dirname(os.path.abspath(sample_video)), f"{timeline_name}_markers.xml")
        output_file = os.path.normpath(output_file)

        with open(output_file, "w", encoding="UTF-8") as f:
            f.write(final_xml)

        QMessageBox.information(self, "XML Generated", f"XML file '{output_file}' generated successfully!")
        logger.info(f"XML generated: {output_file}")
