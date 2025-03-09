import os
from PySide6.QtWidgets import QWidget, QVBoxLayout, QStackedWidget, QListWidget, QHBoxLayout, QSlider, QLabel, QPushButton, QMessageBox, QMenuBar, QMenu
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt
from core.logger import logger
from gui.folder_processor import FolderProcessorWidget
from gui.video_inspector import VideoInspector
from gui.system_monitor_widget import SystemMonitorWidget
from gui.about_dialog import create_about_dialog
from core.xml.generator import create_timeline_xml, prettify
from utils.motion_file_manager import load_motion_data

class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("mainWindow")
        self.setWindowTitle("Premiere Marker Generator")
        self.setMinimumSize(800, 600)
        self.resize(1000, 700)

        main_layout = QVBoxLayout()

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

        self.folderProcessor = FolderProcessorWidget(live_thumbnail=True)
        self.folderProcessor.processingCompleted.connect(self.onProcessingCompleted)
        self.stack.addWidget(self.folderProcessor)

        self.inspectorPage = QWidget()
        inspectorLayout = QHBoxLayout()

        self.videoListWidget = QListWidget()
        self.videoListWidget.itemClicked.connect(self.loadVideoInInspector)
        inspectorLayout.addWidget(self.videoListWidget, 1)

        rightLayout = QVBoxLayout()
        self.videoInspector = VideoInspector(live_thumbnail=True)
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

        # Pastikan halaman default adalah folderProcessor
        self.stack.setCurrentWidget(self.folderProcessor)

        self.processedVideos = {}
        self.video_metadata = {}
        self.threshold_value = 10

    def showAboutDialog(self) -> None:
        dialog = create_about_dialog(self)
        dialog.exec()

    def onProcessingCompleted(self, results: dict, metadata: dict) -> None:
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
            meta = self.video_metadata.get(first_video, {})
            self.videoInspector.loadVideoFile(first_video, self.processedVideos[first_video], metadata=meta)
            self.videoInspector.setThreshold(self.threshold_value)
            self.videoListWidget.setCurrentRow(0)

    def loadVideoInInspector(self, item) -> None:
        video_name = item.text()
        video_path = None
        for vp in self.processedVideos:
            if os.path.basename(vp) == video_name:
                video_path = vp
                break

        if video_path:
            logger.debug(f"Loading video in QMediaPlayer: {video_path}")
            meta = self.video_metadata.get(video_path, {})
            self.videoInspector.loadVideoFile(video_path, self.processedVideos[video_path], metadata=meta)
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

            motion_dict = load_motion_data(video_path)
            if not motion_dict:
                raw_data = self.processedVideos[video_path]
                if raw_data is None:
                    raw_data = []
                motion_dict = {f: (dx, dy) for (f, dx, dy) in raw_data}

            markers = [f for (f, (dx, dy)) in motion_dict.items() if abs(dx) > threshold or abs(dy) > threshold]
            markers_offset = [m + timeline_offset for m in markers]
            all_markers.extend(markers_offset)
            timeline_offset += meta["frame_count"]
            metadata_list.append(meta)

        if sorted_paths:
            sample_video = sorted_paths[0]
            timeline_name = os.path.basename(os.path.dirname(os.path.abspath(sample_video)))
        else:
            timeline_name = "Untitled"

        from core.xml.generator import create_timeline_xml, prettify
        xmeml = create_timeline_xml(video_files, metadata_list, timeline_name, markers=all_markers)
        xml_str = prettify(xmeml)
        doctype = "<!DOCTYPE xmeml>"
        final_xml = xml_str.replace('<?xml version="1.0" encoding="UTF-8"?>',
                                     '<?xml version="1.0" encoding="UTF-8"?>\n' + doctype,
                                     1)

        if sorted_paths:
            output_file = os.path.join(os.path.dirname(os.path.abspath(sample_video)), f"{timeline_name}_markers.xml")
        else:
            output_file = os.path.join(os.getcwd(), "untitled_markers.xml")
        output_file = os.path.normpath(output_file)

        with open(output_file, "w", encoding="UTF-8") as f:
            f.write(final_xml)

        QMessageBox.information(self, "XML Generated", f"XML file '{output_file}' generated successfully!")
        logger.info(f"XML generated: {output_file}")
