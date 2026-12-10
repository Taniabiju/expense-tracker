import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VENV_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"

if not VENV_PYTHON.exists():
    print("Creating virtual environment...")
    subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=True)

result = subprocess.run(
    [str(VENV_PYTHON), "-c", "import flask"],
    cwd=ROOT,
)
if result.returncode != 0:
    print("Installing Flask...")
    subprocess.run([str(VENV_PYTHON), "-m", "pip", "install", "Flask"], cwd=ROOT, check=True)

print("Starting Expense Tracker at http://127.0.0.1:5000")
os.chdir(ROOT)
subprocess.run(
    [
        str(VENV_PYTHON),
        "-m",
        "flask",
        "--app",
        "expensetracker.app",
        "run",
        "--debug",
        "--host",
        "127.0.0.1",
        "--port",
        "5000",
    ],
    check=False,
)
