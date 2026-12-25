"""on_windows.py at 150 percent, for the Windows jobs, which run a script with the checkout alone."""
import runpy
import sys
from pathlib import Path

sys.argv[2:] = ['1.5']
runpy.run_path(str(Path(__file__).with_name('on_windows.py')), run_name='__main__')
