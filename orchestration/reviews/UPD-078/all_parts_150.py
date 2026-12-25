"""Everything about the PO Solver tab on real windows at 150 percent, the usual setting of a laptop."""
import runpy
import sys
from pathlib import Path

sys.argv[2:] = ['1.5']
runpy.run_path(str(Path(__file__).with_name('all_parts.py')), run_name='__main__')
