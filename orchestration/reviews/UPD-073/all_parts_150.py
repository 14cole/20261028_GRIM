"""Everything that this folder checks, on real windows at 150 percent, the usual setting of a laptop."""
import runpy
import sys
from pathlib import Path

sys.argv[2:] = ['1.5', 'entered,changed,stopped,again,names,plotted,shown,assembly,closed,kept,blocks,dropped,once,sizes,answers']
runpy.run_path(str(Path(__file__).with_name('on_windows.py')), run_name='__main__')
