import sys
import subprocess
import pkg_resources
import os


def install_missing_packages():
    logger = None
    try:
        import logging

        logger = logging.getLogger("Installer")
    except Exception:
        pass

    requirements_path = os.path.join(os.path.dirname(__file__), "requirements.txt")
    if not os.path.exists(requirements_path):
        if logger:
            logger.debug("requirements.txt not found.")
        else:
            print("requirements.txt not found.")
        return

    with open(requirements_path, "r", encoding="utf-8") as req_file:
        required = req_file.read().splitlines()
    # Remove empty lines and comments
    required = [
        pkg.strip() for pkg in required if pkg.strip() and not pkg.startswith("#")
    ]

    installed = {pkg.key for pkg in pkg_resources.working_set}

    for package in required:
        package_name = package.split("==")[0].strip()
        if package_name.lower() not in installed:
            if logger:
                logger.debug(f"Installing missing package: {package}")
            else:
                print(f"Installing missing package: {package}")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
