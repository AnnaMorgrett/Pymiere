import os
from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QSlider, QLabel, QPushButton, QMessageBox
from PySide6.QtCore import Qt
from core.logger import logger
from gui.components.video_inspector import VideoInspector
from utils.motion_file_manager import load_motion_data

class TimelineWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Timeline")
        self.resize(1000, 700)
        
        # Central widget & layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Layout horizontal: daftar video dan panel inspector
        h_layout = QHBoxLayout()
        self.videoListWidget = QListWidget()
        self.videoListWidget.itemClicked.connect(self.load_video)
        h_layout.addWidget(self.videoListWidget, 1)
        
        # Panel kanan berisi video inspector dan kontrol
        right_layout = QVBoxLayout()
        self.videoInspector = VideoInspector(live_thumbnail=True)
        right_layout.addWidget(self.videoInspector, 5)
        
        # Kontrol threshold
        threshold_layout = QHBoxLayout()
        self.thresholdLabel = QLabel("Threshold: 10")
        self.thresholdSlider = QSlider(Qt.Horizontal)
        self.thresholdSlider.setRange(0, 50)
        self.thresholdSlider.setValue(10)
        self.thresholdSlider.valueChanged.connect(self.on_threshold_changed)
        threshold_layout.addWidget(self.thresholdLabel)
        threshold_layout.addWidget(self.thresholdSlider)
        right_layout.addLayout(threshold_layout)
        
        # Tombol XML generator
        self.xmlButton = QPushButton("Generate XML Markers")
        self.xmlButton.clicked.connect(self.generate_xml)
        right_layout.addWidget(self.xmlButton)
        
        h_layout.addLayout(right_layout, 3)
        main_layout.addLayout(h_layout)
        
        # Data internal
        self.processedVideos = {}  # Berisi data motion per video
        self.video_metadata = {}   # Metadata video
        self.threshold_value = 10

    def load_video(self, item) -> None:
        video_name = item.text()
        video_path = None
        for vp in self.processedVideos:
            if os.path.basename(vp) == video_name:
                video_path = vp
                break
        if video_path:
            meta = self.video_metadata.get(video_path, {})
            self.videoInspector.loadVideoFile(video_path, self.processedVideos[video_path], metadata=meta)
            self.videoInspector.setThreshold(self.threshold_value)

    def on_threshold_changed(self, val: int) -> None:
        self.threshold_value = val
        self.thresholdLabel.setText(f"Threshold: {val}")
        self.videoInspector.setThreshold(val)

    def generate_xml(self) -> None:
        if not self.processedVideos:
            QMessageBox.warning(self, "No videos", "No videos processed.")
            return
        
        from core.xml.generator import create_timeline_xml, prettify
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

# Jika ingin menjalankan window ini secara mandiri:
if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    import sys
    app = QApplication(sys.argv)
    window = TimelineWindow()
    window.show()
    sys.exit(app.exec())
