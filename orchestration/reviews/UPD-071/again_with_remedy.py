"""again.py with the tried remedy, for the Windows run."""
import runpy
import sys
from pathlib import Path

sys.argv[2:] = ['30', 'seal']
runpy.run_path(str(Path(__file__).with_name('again.py')), run_name='__main__')
