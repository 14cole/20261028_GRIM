"""Everything that this folder checks, on real windows at 100 percent, for the Windows run of a revision."""
import runpy
import sys
from pathlib import Path

sys.argv[2:] = ['1', 'entered,changed,stopped,again,names,plotted,shown,assembly,closed,kept,blocks,dropped,once,sizes,answers,tests.test_po_solver']
runpy.run_path(str(Path(__file__).with_name('on_windows.py')), run_name='__main__')
