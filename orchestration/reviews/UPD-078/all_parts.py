"""Everything about the PO Solver tab on Windows, on real windows with real fonts, on a screen of 1920 x 1080.

    all_parts.py CHECKOUT [SCALE]        (all_parts_150.py is the same with 1.5)

The colors and the eyes (colors_and_eyes.py), all parts of UPD-073's checks, and the project's own tests of the tab.
"""
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree, scale = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else '1'
OLD = HERE.parent / 'UPD-073'
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           QT_SCALE_FACTOR=scale, PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
own = [('lot', '80', '1'), ('lot', '80', '2'), ('solve,broken',), ('names',)] if scale == '1' else [('lot', '80', '3'), ('names',)]
runs = [*((HERE / 'colors_and_eyes.py', *part) for part in own),
        *((OLD / 'tab_runs.py', part) for part in 'entered changed stopped again names plotted shown assembly closed kept blocks dropped once moment'.split()),
        (OLD / 'tab_window.py', 'sizes'), (OLD / 'tab_window.py', 'answers'), *([('-m', 'unittest', 'tests.test_po_solver')] if scale == '1' else [])]
bad = 0
for script, *arguments in runs:
    mine = isinstance(script, Path)
    print(f"=== {script.name + ' ' if mine else ''}{' '.join(arguments)}, scale {scale}", flush=True)
    began, work = time.monotonic(), tempfile.mkdtemp()
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', *([str(script)] if mine else [script]), *arguments], cwd=tree / 'tools/GHOST', env=dict(env, WORK=work), timeout=600,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, code = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, code = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing after ten minutes'
    lines = [line for line in text.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
    fine = 'ALL RIGHT' in text or any(line.startswith('OK') for line in lines)
    bad += not fine
    print('\n'.join(line[:420] for line in lines[-60:]), f"\n({time.monotonic() - began:.0f} s, ended with {code}){'' if fine else '  LOOK HERE'}", flush=True)
print('every part is right' if not bad else f'{bad} parts to look at')
sys.exit(bool(bad))
