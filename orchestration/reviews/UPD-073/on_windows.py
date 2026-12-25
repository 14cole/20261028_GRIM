"""The PO Solver tab with its list of runs on Windows with real windows and real fonts, on a screen of 1920 x 1080.

    on_windows.py CHECKOUT [SCALE [PART,PART]]        (1 or 1.5; on_windows_150.py is the same with 1.5)

tab_runs.py and tab_window.py of this folder, and the project's own tests of the tab, with real windows. The other Windows jobs run without a screen ("offscreen").
"""
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree, scale = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else '1'
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           QT_SCALE_FACTOR=scale, PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
runs = 'entered changed stopped again names plotted shown assembly closed kept blocks dropped once'.split() if scale == '1' else ['shown', 'dropped']
wanted = sys.argv[3].split(',') if len(sys.argv) > 3 else None
for script, *arguments in (*((HERE / 'tab_runs.py', part) for part in runs), (HERE / 'tab_window.py', 'sizes'), (HERE / 'tab_window.py', 'answers'), *([('-m', 'unittest', 'tests.test_po_solver')] if scale == '1' else [])):
    if wanted and arguments[-1] not in wanted:
        continue
    own = isinstance(script, Path)
    print(f"=== {script.name + ' ' if own else ''}{' '.join(arguments)}, scale {scale}", flush=True)
    began, work = time.monotonic(), tempfile.mkdtemp()
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', *([str(script)] if own else [script]), *arguments], cwd=tree / 'tools/GHOST', env=dict(env, WORK=work), timeout=600,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, code = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, code = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing after ten minutes'
    lines = [line for line in text.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
    print('\n'.join(line[:420] for line in lines[-60:]), f'\n({time.monotonic() - began:.0f} s, ended with {code})', flush=True)
