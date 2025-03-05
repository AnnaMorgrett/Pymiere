from abc import ABC, abstractmethod

class IPlugin(ABC):
    """
    Base interface for plugins.
    A plugin can add buttons, additional workers, or new features.
    """
    @abstractmethod
    def register(self, main_window) -> None:
        """
        Called when the plugin is loaded.
        The main_window is provided so the plugin can add widgets, menus, or features.
        """
        pass
