#!/usr/bin/env python3
import sys
import os
from requirements_installer import install_missing_packages

# ==========================
# Flag Global
# ==========================
DEBUG_MODE = False          # True: akan menampilkan logging level DEBUG, False: menampilkan WARNING ke atas
LIVE_THUMBNAIL = False     # True: menampilkan live thumbnail, False: mematikan live thumbnail

def set_logging_level(debug_mode):
    from core.logger import logger
    import logging
    if debug_mode:
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.WARNING)

# Pastikan paket-paket dari requirements.txt sudah ter-install
install_missing_packages()

from PySide6.QtWidgets import QApplication
from core.logger import logger
from gui.main_window import MainWindow

def main():
    # Atur level logging sesuai DEBUG_MODE
    set_logging_level(DEBUG_MODE)

    app = QApplication(sys.argv)
    
    # Opsional: load stylesheet
    style_path = os.path.join(os.path.dirname(__file__), "styles", "styles.css")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    
    main_win = MainWindow(live_thumbnail=LIVE_THUMBNAIL)
    main_win.show()
    logger.info("Application started.")
    exit_code = app.exec()
    logger.info("Application exited.")
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
