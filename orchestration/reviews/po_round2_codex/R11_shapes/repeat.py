"""Recreate the 1,000 shapes, then the paired controls, then summarize."""
from pathlib import Path
import subprocess
import sys

if __name__=='__main__':
    for script in ('recognition.py','poses.py','report.py'):
        subprocess.run([sys.executable,str(Path(__file__).with_name(script))],check=True)
