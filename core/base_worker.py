from PySide6.QtCore import QObject, QRunnable, Signal

class BaseWorkerSignals(QObject):
    progress = Signal(int)
    finished = Signal(object)  # Emits any data

class BaseWorker(QRunnable):
    """
    Base interface for workers.
    Subclasses must override the run() method.
    """
    def __init__(self) -> None:
        super().__init__()
        self.signals = BaseWorkerSignals()

    def run(self) -> None:
        raise NotImplementedError("Subclass must implement run() method.")
