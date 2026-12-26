"""The checks of UPD-106, 107 and 109 on Windows, one after the other, each alone on the screen (1920 x 1080).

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
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', TREE=str(tree), AT_MOST='170',
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028', HERE.parent / 'UPD-013_014', HERE.parent.parent / 'checks'))))
noise = 'propagateSizeHints', 'findfont', 'plugin does not support', 'QFont::fromString', 'setPointSize'
cross, handover = HERE.parent.parent / 'cross_review' / 'scripts', HERE.parent / 'UPD-102_to_104' / 'handover.py'
for script, *more in ((HERE / 'directions.py', '21', '100'), (HERE / 'directions.py', '22', '100'), (HERE / 'compare_numbers.py', '21', '60'), (HERE / 'isar_pairs.py', '21', '90'), (HERE / 'isar_pairs.py', '22', '90'), (HERE.parent / 'UPD-107' / 'chains.py', '21', '60'), (HERE.parent / 'UPD-109' / 'circles.py', '21', '60'),
                      (cross / 'plot_compare.py',), (cross / 'plot_findings.py', '2', '3', '4'), (cross / 'plot_findings.py', '9', '11', '12', '13', '14'), (cross / 'plot_findings2.py', '1', '10'), (cross / 'plot_f7.py',), (cross / 'two_numberings.py',), (cross / 'way_around.py',),
                      (handover,)):
    began = time.monotonic()
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', str(script), *more], cwd=tempfile.mkdtemp(), env=dict(env, WORK=tempfile.mkdtemp()), timeout=200,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
    print(f'=== {script.name} {" ".join(more)} ({time.monotonic() - began:.0f} s, ended with {ended})')
    print('\n'.join(line[:500] for line in lines[-60:]), flush=True)
