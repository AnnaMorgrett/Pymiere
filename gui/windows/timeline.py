import os
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QSlider, QLabel, QPushButton, QMessageBox
from PySide6.QtCore import Qt, Slot
from core.logger import logger
from core.xml.generator import create_timeline_xml, prettify
from utils.motion_file_manager import load_motion_data
from gui.components.video_list_item_widget import VideoListItemWidget
from gui.components.responsive_video_container import ResponsiveVideoContainer
from gui.components.overlay import OverlayWidget
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtCore import QUrl
from utils.file_utils import generate_thumbnail

# Kelas VideoInspector – menangani pemutaran video dan overlay motion marker
class VideoInspector(QWidget):
    def __init__(self, live_thumbnail=True, parent=None) -> None:
        super().__init__(parent)
        self.live_thumbnail = live_thumbnail
        self.setWindowTitle("Video Inspector")
        self.resize(1000, 600)

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

        self.container = ResponsiveVideoContainer(aspect_ratio=16/9, parent=self)
        self.player.setVideoOutput(self.container.video_widget)

        self.overlay = OverlayWidget(parent=self.container.video_widget)
        self.overlay.raise_()

        self.thumbnailLabel = QLabel(self.container)
        self.thumbnailLabel.setAlignment(Qt.AlignCenter)
        self.thumbnailLabel.setStyleSheet("background-color: black;")
        if self.live_thumbnail:
            self.thumbnailLabel.show()
        else:
            self.thumbnailLabel.hide()

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(self.container, stretch=1)

        controls_layout = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.playPause)
        controls_layout.addWidget(self.play_button)

        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stopVideo)
        controls_layout.addWidget(self.stop_button)

        self.motion_label = QLabel("Frame: -, dx: -, dy: -")
        controls_layout.addWidget(self.motion_label)

        main_layout.addLayout(controls_layout)

        self.isPlaying = False
        self.raw_data = {}
        self.threshold_value = 10

        self.player.positionChanged.connect(self.on_position_changed)
        self.player.playbackStateChanged.connect(self.on_playback_state_changed)

    def loadVideoFile(self, video_path: str, raw_data_list=None, metadata=None):
        logger.debug(f"Loading video: {video_path}")
        self.stopVideo()

        loaded_data = load_motion_data(video_path)
        if loaded_data:
            self.raw_data = loaded_data
        else:
            if raw_data_list:
                self.raw_data = {f: (dx, dy) for (f, dx, dy) in raw_data_list}
            else:
                self.raw_data = {}

        self.player.setSource(QUrl.fromLocalFile(video_path))
        self.audio_output.setVolume(1.0)
        self.overlay.clearOverlay()
        self.play_button.setText("Play")
        self.isPlaying = False

        if self.live_thumbnail:
            thumb = generate_thumbnail(video_path, thumb_width=320, thumb_height=180, last_frame=False)
            if not thumb.isNull():
                self.thumbnailLabel.setPixmap(thumb)
                self.thumbnailLabel.show()
            else:
                self.thumbnailLabel.clear()
        else:
            self.thumbnailLabel.hide()

        if metadata and 'width' in metadata and 'height' in metadata:
            w = metadata['width']
            h = metadata['height']
            if h > 0 and w > 0:
                ratio = w / h
                self.container.setAspectRatio(ratio)

    def setThreshold(self, value: int) -> None:
        self.threshold_value = value

    def playPause(self) -> None:
        if self.isPlaying:
            self.pauseVideo()
        else:
            self.playVideo()

    def playVideo(self) -> None:
        self.player.play()
        self.isPlaying = True
        self.play_button.setText("Pause")
        logger.debug("Video playing.")

    def pauseVideo(self) -> None:
        self.player.pause()
        self.isPlaying = False
        self.play_button.setText("Play")
        logger.debug("Video paused.")

    def stopVideo(self) -> None:
        self.player.stop()
        self.isPlaying = False
        self.play_button.setText("Play")
        logger.debug("Video stopped.")
        if self.live_thumbnail and self.thumbnailLabel.pixmap():
            self.thumbnailLabel.show()

    @Slot(int)
    def on_position_changed(self, position_ms: int):
        if not self.raw_data:
            self.motion_label.setText("Frame: -, dx: -, dy: -")
            self.overlay.clearOverlay()
            return

        frame_rate = 25.0
        frame_index = int((position_ms / 1000.0) * frame_rate)

        dx, dy = 0.0, 0.0
        if frame_index in self.raw_data:
            dx, dy = self.raw_data[frame_index]
            if abs(dx) > self.threshold_value or abs(dy) > self.threshold_value:
                self.overlay.updateOverlay(dx, dy)
            else:
                self.overlay.clearOverlay()
        else:
            self.overlay.clearOverlay()

        self.motion_label.setText(f"Frame: {frame_index}, dx: {dx:.2f}, dy: {dy:.2f}")

    @Slot(int)
    def on_playback_state_changed(self, state):
        from PySide6.QtMultimedia import QMediaPlayer
        if state == QMediaPlayer.PlayingState:
            if self.live_thumbnail:
                self.thumbnailLabel.hide()
        elif state == QMediaPlayer.StoppedState:
            if self.live_thumbnail and self.thumbnailLabel.pixmap():
                self.thumbnailLabel.show()

# Kelas TimelineWindow – menggabungkan daftar video, VideoInspector, threshold slider, dan XML generation
class TimelineWindow(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Premiere Marker Generator - Timeline")
        main_layout = QHBoxLayout(self)

        # Panel kiri: daftar video
        self.videoListWidget = QListWidget()
        self.videoListWidget.itemClicked.connect(self.loadVideoInInspector)
        main_layout.addWidget(self.videoListWidget, 1)

        # Panel kanan: Video Inspector dan kontrol tambahan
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

        main_layout.addLayout(rightLayout, 3)

        self.setLayout(main_layout)
        self.processedVideos = {}
        self.video_metadata = {}
        self.threshold_value = 10

    def loadData(self, results: dict, metadata: dict) -> None:
        logger.info("Loading data into TimelineWindow.")
        self.processedVideos = results
        self.video_metadata = metadata
        self.videoListWidget.clear()
        sorted_videos = sorted(results.keys())
        for vp in sorted_videos:
            self.videoListWidget.addItem(os.path.basename(vp))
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
            logger.debug(f"Loading video in TimelineWindow: {video_path}")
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
            QMessageBox.information(self, "No videos", "No videos processed.")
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

            markers = [f for f, (dx, dy) in motion_dict.items() if abs(dx) > threshold or abs(dy) > threshold]
            markers_offset = [m + timeline_offset for m in markers]
            all_markers.extend(markers_offset)
            timeline_offset += meta["frame_count"]
            metadata_list.append(meta)

        if sorted_paths:
            sample_video = sorted_paths[0]
            timeline_name = os.path.basename(os.path.dirname(os.path.abspath(sample_video)))
        else:
            timeline_name = "Untitled"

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
