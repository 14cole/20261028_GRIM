"""on_windows.py for the version with the tried remedies: the parts that they concern, the tab's own tests, and how GRIM ends.

    tried_on_windows.py CHECKOUT        (the checkout is changed)
"""
import runpy
import sys
from pathlib import Path

import tried

tried.put_into(sys.argv[1])
sys.argv[2:] = ['1', 'again,names,shown,kept,blocks,dropped,once,sizes,tests.test_po_solver']
runpy.run_path(str(Path(__file__).with_name('on_windows.py')), run_name='__main__')
