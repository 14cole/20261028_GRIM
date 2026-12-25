"""on_windows.py for the version with the tried remedies: the parts that they concern, the tab's own tests, and how GRIM ends.

    tried_on_windows.py CHECKOUT [SCALE]        (the checkout is changed)
"""
import runpy
import sys
from pathlib import Path

import tried

tried.put_into(sys.argv[1])
scale = sys.argv[2] if len(sys.argv) > 2 else '1'
sys.argv[2:] = [scale, 'again,names,shown,kept,blocks,dropped,once,sizes,answers,tests.test_po_solver']
runpy.run_path(str(Path(__file__).with_name('on_windows.py')), run_name='__main__')
