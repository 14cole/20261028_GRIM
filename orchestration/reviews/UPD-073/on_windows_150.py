"""on_windows.py on a screen with 150 percent, the usual setting of a laptop: GRIM then has 1280 x 673 pixels."""
import runpy
import sys
from pathlib import Path

sys.argv[2:] = ['1.5']
runpy.run_path(str(Path(__file__).with_name('on_windows.py')), run_name='__main__')
