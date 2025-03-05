#!/usr/bin/env python3
import sys
import os
from requirements_installer import install_missing_packages

# Install missing packages from requirements.txt
install_missing_packages()

from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow
from core.logger import logger
import importlib
import glob

def load_plugins(main_window):
    plugins_path = os.path.join(os.path.dirname(__file__), "plugins", "*.py")
    for plugin_file in glob.glob(plugins_path):
        filename = os.path.basename(plugin_file)
        if filename.startswith("__"):
            continue
        module_name = filename[:-3]
        module_path = f"plugins.{module_name}"
        try:
            module = importlib.import_module(module_path)
            from plugins.plugin_interface import IPlugin
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, IPlugin) and attr is not IPlugin:
                    plugin_instance = attr()
                    plugin_instance.register(main_window)
        except Exception as e:
            logger.exception(f"Plugin {module_name} failed to load: {e}")

def main():
    app = QApplication(sys.argv)
    style_path = os.path.join(os.path.dirname(__file__), "styles", "styles.css")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    main_win = MainWindow()
    main_win.show()
    load_plugins(main_win)
    logger.info("Application started.")
    exit_code = app.exec()
    logger.info("Application exited.")
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
