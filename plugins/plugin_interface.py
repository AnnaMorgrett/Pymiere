from abc import ABC, abstractmethod

class IPlugin(ABC):
    """
    Base interface for plugins.
    """
    @abstractmethod
    def register(self, main_window) -> None:
        pass
