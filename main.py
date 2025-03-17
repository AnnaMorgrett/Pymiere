#!/usr/bin/env python3
import sys
import os
from requirements_installer import install_missing_packages

# Ensure required packages are installed
install_missing_packages()

import logging
from core.logger import logger

logger.setLevel(logging.DEBUG)  # Set log level to DEBUG

from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow


def main():
    logger.debug("Starting main() function.")
    app = QApplication(sys.argv)

    # Load stylesheet if exists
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
