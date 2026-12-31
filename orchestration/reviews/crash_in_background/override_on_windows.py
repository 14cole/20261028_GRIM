"""override_on_windows.py CHECKOUT: error_in_override.py, and GRIM's PO Solver tab with 0 among the frequencies, on the machine it runs on."""
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, 'error_in_override.py')])
for how in ('away', ''):
    ran = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(here, '..', 'UPD-276', 'odd_entries.py'), sys.argv[1], *how.split()],
                         capture_output=True, text=True, timeout=900)
    print(f'odd_entries.py {how}: exit code {ran.returncode}')
    print('\n'.join('   ' + line for line in ran.stdout.splitlines()), flush=True)
