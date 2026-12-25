"""The PO Solver tab on Windows with real windows and real fonts, on a screen of 1920 x 1080.

    on_windows.py CHECKOUT [SCALE]        (1 or 1.5; on_windows_150.py is the same with 1.5)

tab_window.py, tab_use.py, tab_faults.py and shape_view.py, and the project's own tests of the tab and of the Assembly tab, with real windows. The other Windows
jobs run without a screen ("offscreen").
"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

HERE, tree, scale = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else '1'
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           QT_SCALE_FACTOR=scale, PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
for script, *arguments in ((HERE / 'tab_window.py',), (HERE / 'tab_use.py',), (HERE / 'tab_faults.py',), *([(HERE / 'shape_view.py', '8')] if scale == '1' else []),
                           ('-m', 'unittest', 'tests.test_po_solver'), ('-m', 'unittest', 'tests.test_assembly_grim')):
    own = isinstance(script, Path)
    print(f"=== {script.name if own else ' '.join(arguments)}, scale {scale}", flush=True)
    began = time.monotonic()
    run = subprocess.run([sys.executable, '-W', 'ignore', *([str(script), str(tree)] if own else [script]), *arguments], cwd=tree / 'tools/GHOST', env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    lines = [line for line in run.stdout.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
    print('\n'.join(line[:420] for line in lines[-45:]), f'\n({time.monotonic() - began:.0f} s, ended with {run.returncode})', flush=True)
