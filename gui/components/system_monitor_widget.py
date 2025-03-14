import psutil
import GPUtil
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QProgressBar
from PySide6.QtCore import QTimer
from core.logger import logger


class SystemMonitorWidget(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(15)
        self.setLayout(main_layout)

        cpu_layout = QHBoxLayout()
        cpu_layout.setSpacing(5)

        self.cpu_label = QLabel("CPU 0%")
        self.cpu_bar = QProgressBar()
        self.cpu_bar.setRange(0, 100)
        self.cpu_bar.setFixedHeight(10)
        self.cpu_bar.setTextVisible(False)

        cpu_layout.addWidget(self.cpu_label)
        cpu_layout.addWidget(self.cpu_bar)
        main_layout.addLayout(cpu_layout)

        gpu_layout = QHBoxLayout()
        gpu_layout.setSpacing(5)

        self.gpu_label = QLabel("GPU 0%")
        self.gpu_bar = QProgressBar()
        self.gpu_bar.setRange(0, 100)
        self.gpu_bar.setFixedHeight(10)
        self.gpu_bar.setTextVisible(False)

        gpu_layout.addWidget(self.gpu_label)
        gpu_layout.addWidget(self.gpu_bar)
        main_layout.addLayout(gpu_layout)

        vram_layout = QHBoxLayout()
        vram_layout.setSpacing(5)

        self.vram_label = QLabel("VRAM 0MB")
        self.vram_bar = QProgressBar()
        self.vram_bar.setTextVisible(False)
        self.vram_bar.setFixedHeight(10)

        vram_layout.addWidget(self.vram_label)
        vram_layout.addWidget(self.vram_bar)
        main_layout.addLayout(vram_layout)

        main_layout.addStretch()

        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start()

        self.update_stats()

    def update_stats(self) -> None:
        try:
            cpu_percent = psutil.cpu_percent(interval=0.0)
            self.cpu_label.setText(f"CPU {cpu_percent:.0f}%")
            self.cpu_bar.setValue(int(cpu_percent))

            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                gpu_load = int(gpu.load * 100)
                self.gpu_label.setText(f"GPU {gpu_load}%")
                self.gpu_bar.setValue(gpu_load)

                used_vram = int(gpu.memoryUsed)
                total_vram = int(gpu.memoryTotal)
                self.vram_label.setText(f"VRAM {used_vram}MB")
                self.vram_bar.setRange(0, total_vram)
                self.vram_bar.setValue(used_vram)
            else:
                self.gpu_label.setText("GPU 0%")
                self.gpu_bar.setValue(0)
                self.vram_label.setText("VRAM 0MB")
                self.vram_bar.setRange(0, 100)
                self.vram_bar.setValue(0)

        except Exception as e:
            logger.exception("Error updating usage stats:")
            self.cpu_label.setText("CPU Err")
            self.gpu_label.setText("GPU Err")
            self.vram_label.setText("VRAM Err")
            self.cpu_bar.setValue(0)
            self.gpu_bar.setValue(0)
            self.vram_bar.setValue(0)
