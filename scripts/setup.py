import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

if sys.version_info[:2] != (3, 12):
    raise SystemExit("Python 3.12 required in .venv")


def run(*args):
    subprocess.run(args, check=True)


pip = [sys.executable, "-m", "pip", "install"]
light = os.getenv("DOCSORT_LIGHT") == "1"
print(platform.platform(), sys.version)
run(*pip, "-r", "requirements.txt")
if not light:
    try:
        if platform.system() == "Darwin" and platform.machine() == "arm64":
            run(*pip, "-r", "requirements-macos-arm64.lock")
        else:
            run(*pip, "-r", "advanced.txt", "pyinstaller")
    except subprocess.CalledProcessError:
        print("Advanced dependencies incomplete. Using available classifiers.")
try:
    run(*pip, "--only-binary=:all:", "tesserocr==2.13.0")
except subprocess.CalledProcessError:
    print("Optional OCR wheel unavailable. Install Tesseract separately.")
run(sys.executable, "-m", "pip", "check")
npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
run(npm, "ci", "--no-audit", "--no-fund")
run("node", "-e", "require('electron')")
run(npm, "run", "build")
from backend.database.store import connect

home = Path(
    os.getenv("DOCSORT_HOME")
    or Path(os.getenv("APPDATA") or Path.home() / "Library" / "Application Support")
    / "DocSort AI"
)
connect(home)
if not light and not Path("resources/minilm/model.safetensors").exists():
    try:
        from sentence_transformers import SentenceTransformer

        SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2",
            revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
        ).save("resources/minilm")
    except Exception:
        print("MiniLM unavailable. TF-IDF fallback enabled.")
from backend.ml.classify import choose
from backend.services.extract import ocr_ready
from scripts.demo import create

create(Path("datasets/Demo"))
print(
    "OCR:",
    ocr_ready(),
    "Ollama:",
    shutil.which("ollama"),
    "Classifier:",
    choose("Lightweight" if light else "Best validation")[0],
)
run(sys.executable, "-m", "pytest", "-q")
run(npm, "test")
