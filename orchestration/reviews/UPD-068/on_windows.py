"""The number of bounces and the view of the rays on Windows, with real windows and real fonts, on a screen of 1920 x 1080.

    on_windows.py CHECKOUT

rays_window.py at 100 and 150 percent, the parts of all_bounces.py that need no full-wave solution, and the project's own tests of the rays. The other
Windows jobs run without a screen ("offscreen").
"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
tests = sorted(path.stem for path in (tree / 'tools/GHOST/tests').glob('test_*ray*.py')) or ['test_po_solver']
for scale, script, *arguments in (('1', HERE / 'rays_window.py'), ('1.5', HERE / 'rays_window.py'), ('1', HERE / 'all_bounces.py', 'left,rays,time'),
                                  *(('1', '-m', 'unittest', f'tests.{name}') for name in tests)):
    own = isinstance(script, Path)
    print(f"=== {script.name if own else ' '.join(arguments)}, scale {scale}", flush=True)
    began = time.monotonic()
    run = subprocess.run([sys.executable, '-W', 'ignore', *([str(script), str(tree)] if own else [script]), *arguments], cwd=tree / 'tools/GHOST',
                         env=dict(env, QT_SCALE_FACTOR=scale), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    lines = [line for line in run.stdout.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
    print('\n'.join(line[:420] for line in lines[-45:]), f'\n({time.monotonic() - began:.0f} s, ended with {run.returncode})', flush=True)
