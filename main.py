#!/usr/bin/env python3
import sys
import os
import importlib
from PySide6.QtWidgets import QApplication
from plugins.plugin_interface import IPlugin
from gui.main_window import MainWindow
from core.logger import logger

def load_plugins(main_window: MainWindow) -> None:
    """
    Load plugins located in the 'plugins' folder.
    Each plugin is expected to have a class that inherits from IPlugin.
    """
    plugins_dir = os.path.join(os.path.dirname(__file__), "plugins")
    if not os.path.isdir(plugins_dir):
        return  # No plugins folder
    for filename in os.listdir(plugins_dir):
        if filename.endswith(".py") and not filename.startswith("__"):
            module_name = filename[:-3]
            module_path = f"plugins.{module_name}"
            try:
                module = importlib.import_module(module_path)
                # Look for classes inheriting from IPlugin
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, IPlugin)
                        and attr is not IPlugin
                    ):
                        plugin_instance = attr()
                        plugin_instance.register(main_window)
            except Exception as e:
                logger.exception(f"Plugin {module_name} failed to load: {e}")

def main() -> None:
    try:
        app = QApplication(sys.argv)

        # Optional: load stylesheet
        style_path = os.path.join(os.path.dirname(__file__), "styles.css")
        if os.path.exists(style_path):
            with open(style_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())

        main_win = MainWindow()
        main_win.show()

        # Load plugins
        load_plugins(main_win)

        logger.info("Application started.")
        exit_code = app.exec()
        logger.info("Application exited.")
        sys.exit(exit_code)
    except Exception as e:
        logger.exception("Fatal error occurred:")
        sys.exit(1)

if __name__ == "__main__":
    main()
