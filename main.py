#!/usr/bin/env python3
import sys
import os
import logging
from core.logger import logger
from requirements_installer import install_missing_packages
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

# Ensure required packages are installed
install_missing_packages()
logger.setLevel(logging.DEBUG)  # Set log level to DEBUG


def main():
    logger.debug("Starting main() function.")
    app = QApplication(sys.argv)

    # Load stylesheet if it exists
    style_path = os.path.join(os.path.dirname(__file__), "styles", "styles.css")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
        logger.debug(f"Stylesheet loaded from {style_path}.")
    else:
        logger.debug("No stylesheet found.")

    main_win = MainWindow()
    main_win.show()
    logger.info("Application started.")
    exit_code = app.exec()
    logger.info("Application exited.")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
