#!/usr/bin/env python3
import sys
import os
from requirements_installer import install_missing_packages

# Ensure that required packages from requirements.txt are installed.
install_missing_packages()

import threading
import uvicorn
import logging
from core.logger import logger
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

def run_fastapi():
    """
    Run the FastAPI server in this thread.
    The server will be accessible at http://0.0.0.0:8000.
    """
    # Run the FastAPI app from web_controller.py with uvicorn.
    uvicorn.run("web_controller:app", host="0.0.0.0", port=8000, log_level="info")

def main():
    # Start the FastAPI server in a background thread.
    fastapi_thread = threading.Thread(target=run_fastapi, daemon=True)
    fastapi_thread.start()
    
    # Initialize the PySide6 application (desktop GUI).
    app = QApplication(sys.argv)
    
    # Load stylesheet if available.
    style_path = os.path.join(os.path.dirname(__file__), "styles", "styles.css")
    if os.path.exists(style_path):
        with open(style_path, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    
    main_win = MainWindow()
    main_win.show()
    logger.info("Application started with integrated FastAPI controller.")
    exit_code = app.exec()
    logger.info("Application exited.")
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
