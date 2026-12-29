import subprocess
import sys

args = [
    "-m",
    "PyInstaller",
    "--noconfirm",
    "--name",
    "docsort-server",
    "--collect-data",
    "langdetect",
    "--collect-all",
    "pypdfium2_raw",
    "--collect-binaries",
    "xgboost",
    "--collect-data",
    "xgboost",
    "--collect-binaries",
    "river",
    "--hidden-import",
    "sklearn",
    "--collect-all",
    "faiss",
    "--collect-submodules",
    "uvicorn",
    "--hidden-import",
    "sqlalchemy.dialects.sqlite",
    "--exclude-module",
    "pytest",
    "server.py",
]
subprocess.run([sys.executable, *args], check=True)
