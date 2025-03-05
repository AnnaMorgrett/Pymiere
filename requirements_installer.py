import sys
import subprocess
import pkg_resources
import os

def install_missing_packages():
    requirements_path = os.path.join(os.path.dirname(__file__), "requirements.txt")
    if not os.path.exists(requirements_path):
        print("requirements.txt tidak ditemukan.")
        return

    with open(requirements_path, "r", encoding="utf-8") as req_file:
        required = req_file.read().splitlines()
    # Hilangkan baris kosong dan komentar
    required = [pkg.strip() for pkg in required if pkg.strip() and not pkg.startswith("#")]
    
    installed = {pkg.key for pkg in pkg_resources.working_set}
    
    for package in required:
        # Jika paket ditulis dengan versi (misalnya, "PySide6==6.5.0"), ambil nama paketnya
        package_name = package.split("==")[0].strip()
        if package_name.lower() not in installed:
            print(f"Instalasi paket yang hilang: {package}")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
