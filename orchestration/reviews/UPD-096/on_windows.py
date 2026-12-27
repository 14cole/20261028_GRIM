"""choose.py on Windows, alone on the screen (1920 x 1080), so that no other window closes its lists: three scalings, twice each.

    on_windows.py CHECKOUT
"""
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', TREE=str(tree),
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028', HERE.parent.parent / 'checks' / 'moved'))))
for scale in ('1', '1.25', '1.5') * 2:
    began = time.monotonic()
    run = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / 'choose.py')], cwd=tree / 'tools/GHOST', env=dict(env, WORK=tempfile.mkdtemp(), QT_SCALE_FACTOR=scale), timeout=300,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    lines = [line for line in run.stdout.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line and 'plugin does not support' not in line]
    told = [line for line in lines if not line.startswith('right')]
    print(f'=== scale {scale}: {sum(line.startswith("right") for line in lines)} right, {sum(line.startswith("WRONG") for line in lines)} wrong ({time.monotonic() - began:.0f} s, ended with {run.returncode})')
    print('\n'.join(line[:300] for line in told[-30:]), flush=True)
