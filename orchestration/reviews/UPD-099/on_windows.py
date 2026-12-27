"""The checks of UPD-099 on Windows, one after the other, each alone on the screen (1920 x 1080), at three scalings, and the arrows of number boxes.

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
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', TREE=str(tree), AT_MOST='280',
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028', HERE.parent.parent / 'checks' / 'moved'))))
noise = 'propagateSizeHints', 'findfont', 'plugin does not support', 'QFont::fromString', 'setPointSize'
for script, *more in (('looks.py',), ('view.py',), ('runs.py', 'alone'), ('runs.py', 'waiting'), ('runs.py', 'canceled'), ('runs.py', 'opened'), ('box_arrows.py',)):
    for scale in ('1',) if script == 'runs.py' else ('1', '1.5') if script == 'box_arrows.py' else ('1', '1.25', '1.5'):
        began = time.monotonic()
        try:
            run = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *more], cwd=tree / 'tools/GHOST', env=dict(env, WORK=tempfile.mkdtemp(), QT_SCALE_FACTOR=scale), timeout=300,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
            text, ended = run.stdout, run.returncode
        except subprocess.TimeoutExpired as late:
            text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
        lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
        told = [line for line in lines if not line.startswith('right') and not line.startswith('B64')]
        print(f'=== {script} {" ".join(more)}, scale {scale}: {sum(line.startswith("right") for line in lines)} right, {sum(line.startswith("WRONG") for line in lines)} wrong ({time.monotonic() - began:.0f} s, ended with {ended})')
        print('\n'.join(line[:400] for line in told[-24:]), flush=True)
        if script == 'box_arrows.py':
            print(f'PICTURE AT {scale}'); print('\n'.join(line for line in lines if line.startswith('B64')), flush=True)
