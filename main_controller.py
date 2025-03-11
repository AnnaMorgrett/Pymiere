# File: main_controller.py
"""
Main Controller to launch FastAPI Web Control and the original Desktop GUI.
This controller reserves one CPU core for FastAPI (by setting its CPU affinity)
and allows the processing jobs to utilize the remaining cores.
"""

import multiprocessing
import psutil
import os

def run_fastapi():
    # Set CPU affinity to core 0 for the FastAPI process.
    p = psutil.Process(os.getpid())
    try:
        p.cpu_affinity([0])
    except Exception as e:
        print("Unable to set CPU affinity for FastAPI process:", e)
    import uvicorn
    uvicorn.run("web_controller:app", host="0.0.0.0", port=8000)

def run_gui():
    from main import main
    main()

if __name__ == "__main__":
    fastapi_process = multiprocessing.Process(target=run_fastapi)
    fastapi_process.start()

    gui_process = multiprocessing.Process(target=run_gui)
    gui_process.start()

    fastapi_process.join()
    gui_process.join()
