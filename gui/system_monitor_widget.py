import psutil
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout
from PySide6.QtCore import QTimer
import GPUtil
from core.logger import logger

class SystemMonitorWidget(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.cpu_label = QLabel("CPU: ")
        self.ram_label = QLabel("RAM: ")
        self.gpu_label = QLabel("GPU: N/A")

        layout = QHBoxLayout()
        layout.addWidget(self.cpu_label)
        layout.addWidget(self.ram_label)
        layout.addWidget(self.gpu_label)
        layout.addStretch()
        self.setLayout(layout)

        # Update stats immediately at initialization
        self.update_stats()

        # Update CPU, RAM, and GPU every 3 seconds
        self.timer = QTimer(self)
        self.timer.setInterval(3000)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start()

    def update_stats(self) -> None:
        # CPU & RAM
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            self.cpu_label.setText(f"CPU: {cpu_percent}%")
            used_mb = mem.used // (1024 * 1024)
            total_mb = mem.total // (1024 * 1024)
            self.ram_label.setText(f"RAM: {used_mb} MB / {total_mb} MB")
        except Exception as e:
            logger.exception("Error updating CPU/RAM stats:")
            self.cpu_label.setText("CPU: Error")
            self.ram_label.setText("RAM: Error")

        # GPU
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                self.gpu_label.setText(f"GPU: {gpu.load * 100:.0f}%")
            else:
                self.gpu_label.setText("GPU: No GPUs found")
        except Exception as e:
            logger.exception("Error updating GPU stats:")
            self.gpu_label.setText("GPU: Error")
