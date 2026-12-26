"""The checks of UPD-102 to 104 on Windows, one after the other, each alone on the screen (1920 x 1080).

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
cross = HERE.parent.parent / 'cross_review' / 'scripts'
for script, *more in ((HERE / 'po_more.py', 'paths'), (HERE / 'po_more.py', 'relative'), (HERE / 'po_more.py', 'again'), (HERE / 'parts_owner.py',), (HERE / 'handover.py',), (HERE / 'exodus_random.py', '200', '3'),
                      (HERE / 'small_wave_number.py', '40', '3'), (HERE / 'flat_meshes.py',), (HERE / 'german_boxes.py',), (cross / 'german_entry.py',), (cross / 'assembly_window.py', '3', '4', '6', '7', '8'),
                      (cross / 'po_findings.py', '2'), (cross / 'po_findings.py', '5'), (cross / 'po_findings.py', '6'), (HERE / 'note_picture.py', 'pictures')):
    began = time.monotonic()
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', str(script), *more], cwd=tempfile.mkdtemp(), env=dict(env, WORK=tempfile.mkdtemp()), timeout=180,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
    print(f'=== {script.name} {" ".join(more)} ({time.monotonic() - began:.0f} s, ended with {ended})')
    print('\n'.join(line[:500] for line in lines[-60:]), flush=True)
