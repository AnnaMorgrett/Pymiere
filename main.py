#!/usr/bin/env python3
import sys
import os
from requirements_installer import install_missing_packages

# Pastikan paket-paket dari requirements.txt sudah ter-install
install_missing_packages()

import logging
from core.logger import logger
logger.setLevel(logging.WARNING)  # Set level agar log DEBUG tidak membanjiri terminal

from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    
    # Load stylesheet (jika ada)
    style_path = os.path.join(os.path.dirname(__file__), "styles", "styles.css")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    
    main_win = MainWindow()
    main_win.show()
    logger.info("Application started.")
    exit_code = app.exec()
    logger.info("Application exited.")
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
