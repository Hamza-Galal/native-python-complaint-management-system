"""Start the backend and the GUI together:  python run.py"""

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
HEALTH_URL = "http://localhost:8880/api/health"


def healthy():
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=2) as response:
            return response.status == 200
    except OSError:
        return False


def ensure_environment():
    """Create .venv and install the GUI packages if they are missing."""
    if not VENV_PY.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
    check = [str(VENV_PY), "-c", "import customtkinter, requests, PIL"]
    if subprocess.run(check, capture_output=True).returncode != 0:
        subprocess.check_call([str(VENV_PY), "-m", "pip", "install", "-r",
                               str(ROOT / "gui" / "requirements.txt")])


def main():
    ensure_environment()
    backend = None
    try:
        if not healthy():
            backend = subprocess.Popen(
                [str(VENV_PY), str(ROOT / "src" / "main.py")])
            deadline = time.time() + 30
            while not healthy():
                if backend.poll() is not None or time.time() > deadline:
                    sys.exit("The backend did not start (see the messages above).")
                time.sleep(0.5)
        subprocess.run([str(VENV_PY), str(ROOT / "gui" / "main.py")])
    except KeyboardInterrupt:
        pass
    finally:
        if backend is not None and backend.poll() is None:
            backend.terminate()
            backend.wait()


if __name__ == "__main__":
    main()