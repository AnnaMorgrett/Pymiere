# Premiere Marker Generator

Premiere Marker Generator is a Python desktop application designed to process video files, detect camera motion, and generate XML marker files that are compatible with Adobe Premiere (or similar editing software). This application uses PySide6 for the user interface, OpenCV for video processing, and pymediainfo for extracting video metadata.

The application is built with a modular design that separates the core processing logic from the GUI. It also employs a plugin architecture to allow for easy expansion—such as adding video segmentation, tracking, or audio analysis—without having to make major changes to the core code.

## Key Features

- **Video Folder Selection**: Choose a folder containing .mp4 video files for processing.
- **Metadata Extraction**: Retrieve critical metadata (frame rate, resolution, frame count, etc.) using pymediainfo to ensure consistency between videos.
- **Motion Detection**: Utilize OpenCV's ORB and BFMatcher algorithms to detect camera movement between frames.
- **Asynchronous Processing**: Process videos in parallel using worker threads with QRunnable and QThreadPool, ensuring the UI remains responsive.
- **XML Marker Generation**: Generate XML (XMEML) marker files that can be imported into Adobe Premiere, with markers corresponding to frames where movement exceeds a set threshold.
- **Interactive UI**: Preview video playback with an inspection panel, adjust motion threshold using a slider, and monitor processing progress with progress bars.
- **Plugin Architecture**: Easily extend the application with new features (e.g., video segmentation, object tracking, audio analysis) without modifying core files.
- **Modular Design**: Clear separation between the GUI (located in the gui/ directory) and the processing logic (located in the core/ directory) minimizes interdependencies and simplifies future enhancements.

## Project Structure

The project is organized as follows:

```
my_app/
├── main.py                   # The main entry point of the application
├── styles.css                # CSS stylesheet for the application UI
├── gui/
│   ├── __init__.py
│   ├── main_window.py        # MainWindow class and primary UI initialization
│   ├── folder_processor_widget.py  # Widget for selecting folders and processing videos
│   └── video_inspector_widget.py   # Widget for video preview and playback controls
├── core/
│   ├── __init__.py
│   ├── base_worker.py        # Base class for asynchronous workers
│   ├── video_processing_worker.py  # Worker for processing video (motion detection)
│   ├── motion_detector.py    # Module for camera motion detection using OpenCV
│   ├── metadata_extractor.py # Module for extracting video metadata with pymediainfo
│   └── xml_generator.py      # Module for generating XML marker files
├── plugins/
│   ├── __init__.py
│   ├── plugin_interface.py   # Base interface for plugins
│   └── sample_plugin.py      # A sample plugin that adds a UI button
└── README.md                 # This documentation file
```

- **gui/**: Contains all PySide6 widgets and UI-related code.
- **core/**: Holds the core processing logic, workers, and utility modules.
- **plugins/**: Contains plugins that extend the application's functionality without modifying the core or GUI code.

## Requirements & Dependencies

Ensure you have the following installed:

- Python 3.6+
- PySide6 – For the graphical user interface
  ```bash
  pip install pyside6
  ```
- OpenCV (cv2) – For video processing
  ```bash
  pip install opencv-python
  ```
- pymediainfo – For extracting video metadata
  ```bash
  pip install pymediainfo
  ```
- numpy – For numerical operations and array handling
  ```bash
  pip install numpy
  ```

## Installation & Running

1. Clone the repository or download the source code.

2. (Optional) Create a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # On Linux/MacOS
   .\.venv\Scripts\activate    # On Windows
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   If a requirements.txt is not provided, install each dependency individually as shown above.

4. Run the application:
   ```bash
   python main.py
   ```

## Usage Guide

1. **Select Video Folder**:
   On startup, click the "Select Video Folder" button to choose a folder containing .mp4 files.

2. **Video Processing & Metadata Validation**:
   The application will extract metadata from each video and ensure consistency (e.g., same frame rate, resolution). Inconsistencies will trigger an error message.

3. **Processing Progress**:
   Each video is processed in parallel. Progress bars indicate the processing status for each video file.

4. **Video Inspection**:
   Once processing is complete, the application switches to the inspection page. Select a video from the list on the left to preview it along with motion markers based on the defined threshold.

5. **Adjust Threshold**:
   Use the slider to adjust the motion detection threshold. Frames with motion exceeding this threshold are highlighted with an arrow and a text overlay.

6. **Generate XML Markers**:
   Click the "Generate XML Markers" button to create an XML file with markers. The generated XML file is saved in the same folder as the videos and can be imported into Adobe Premiere.

## Plugin Architecture

One of the standout features of this application is its plugin architecture, which allows you to extend the application's functionality without modifying the core code.

### How Plugins Work

1. **Plugin Interface**:
   Every plugin must inherit from the IPlugin interface (defined in plugins/plugin_interface.py), which requires implementing a register(main_window) method.

2. **Plugin Registration**:
   Upon startup, main.py scans the plugins/ folder, imports each plugin module, and calls the register() method for every class that implements IPlugin. This method can add new UI components, start additional processing workers, or introduce new features.

3. **Example Plugin**:
   The sample plugin (plugins/sample_plugin.py) adds a simple button labeled "Hello from Plugin" to the main UI. You can create more sophisticated plugins, such as those for audio analysis or video segmentation, following the same pattern.

### Adding New Plugins

1. Create a new file in the plugins/ folder, e.g., audio_analyzer_plugin.py.

2. Implement the IPlugin interface:

```python
from .plugin_interface import IPlugin
from PySide6.QtWidgets import QPushButton, QMessageBox

class AudioAnalyzerPlugin(IPlugin):
    def register(self, main_window):
        btn = QPushButton("Audio Analyzer")
        btn.clicked.connect(self.analyze_audio)
        # For example, add the button to the inspector page layout
        if main_window.inspectorPage.layout().count() > 1:
            rightLayout = main_window.inspectorPage.layout().itemAt(1).layout()
            rightLayout.addWidget(btn)

    def analyze_audio(self):
        QMessageBox.information(None, "Audio Analyzer", "Audio analyzer feature not implemented yet.")
```

3. Restart the application. The new plugin will be automatically detected and integrated.

## Architecture & Design Principles

- **Asynchronous Processing**:
  Video processing tasks are run in parallel using asynchronous workers (subclasses of BaseWorker in core/base_worker.py), ensuring the UI remains responsive during heavy processing.

- **Modular Separation**:
  The code is divided between the UI (gui/) and the processing logic (core/), reducing interdependencies and making maintenance and new feature integration easier.

- **Interface & Plugins**:
  The use of the IPlugin interface and plugin architecture enables the seamless addition of new functionalities (e.g., video segmentation, tracking, audio analysis) without altering the core application.

- **Minimal Dependencies**:
  The core processing modules do not depend on GUI components, allowing independent testing and development of processing logic.

## Contributing

Contributions are welcome! To contribute:

1. Fork this repository.
2. Create a branch for your feature or bugfix.
3. Submit a pull request with a detailed description of your changes.

All contributions are greatly appreciated.

## License

This project is licensed under the MIT License. Please refer to the LICENSE file for more details.

## Final Notes

This project is still under active development and may be expanded in the future. If you have suggestions, questions, or ideas for additional features (like video segmentation, object tracking, or audio analysis), please open an issue or submit a pull request.

Happy coding!

# This file is part of the Pymiere project.

# Pymiere uses the PySide6 library, which is licensed under the GNU Lesser General Public License (LGPL).

# Pymiere is free software: you can redistribute it and/or modify

# it under the terms of the GNU Lesser General Public License as published by

# the Free Software Foundation, either version 3 of the License, or

# (at your option) any later version.

# Pymiere is distributed in the hope that it will be useful,

# but WITHOUT ANY WARRANTY; without even the implied warranty of

# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the

# GNU Lesser General Public License for more details.

# You should have received a copy of the GNU Lesser General Public License

# along with Pymiere. If not, see <http://www.gnu.org/licenses/>.
