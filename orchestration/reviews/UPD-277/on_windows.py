"""on_windows.py CHECKOUT: the odd entries of more_entries.py and the way to another window and back, on Windows with Python 3.11."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
wrong = 0
for script, more in (('more_entries.py', []), ('more_entries.py', ['coated']), (os.path.join('..', 'UPD-276', 'odd_entries.py'), []),
                     (os.path.join('..', 'UPD-276', 'odd_entries.py'), ['away'])):
    found = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(here, script), sys.argv[1], *more], capture_output=True, text=True,
                           env=dict(os.environ, QT_QPA_PLATFORM='offscreen'), timeout=1500)
    lines = [line for line in found.stdout.splitlines() if 'inf hours' not in line]
    print(f'== {script} {" ".join(more)}: exit {found.returncode}', *lines[:40], sep='\n', flush=True)
    if found.returncode:
        wrong += 1
        print(found.stderr[-1500:], flush=True)
sys.exit(wrong)
