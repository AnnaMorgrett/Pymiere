from abc import ABC, abstractmethod

class IPlugin(ABC):
    @abstractmethod
    def register(self, main_window) -> None:
        pass
