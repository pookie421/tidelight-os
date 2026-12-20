"""Run the native Files fixture with 1,500 numbered documents."""
from pathlib import Path
import subprocess
import sys

subprocess.run([sys.executable, Path(__file__).with_name("check-tools.py"),
                "--app", "files", "--verbose"], check=True)
