"""The texts in the boxes on Windows with real windows and real fonts, on a screen of 1920 x 1080.

    on_windows.py CHECKOUT

look.py, bounces.py and all_texts.py of this folder, the new test of the tab at four scalings, and all of the tab's tests. The other Windows jobs run without a screen ("offscreen").
"""
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
NEW = 'tests.test_po_solver.PoSolver.test_the_texts_of_the_boxes_are_whole'
jobs = [(scale, name) for scale in ('1', '1.25', '1.5') for name in (('look.py',), ('bounces.py',), ('all_texts.py', 'Dark'), ('all_texts.py', 'Windows Classic'))]
jobs += [(scale, ('-m', 'unittest', NEW)) for scale in ('1', '1.25', '1.5', '1.75')] + [('1', ('-m', 'unittest', 'tests.test_po_solver'))]


def run(job):
    scale, (script, *arguments) = job
    began, work = time.monotonic(), tempfile.mkdtemp()
    command = [str(HERE / script)] if script.endswith('.py') else [script]
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', *command, *arguments], cwd=tree / 'tools/GHOST', env=dict(env, WORK=work, QT_SCALE_FACTOR=scale), timeout=900,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, code = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, code = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing after 15 minutes'
    lines = [line for line in text.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line and not line.startswith('right ')]
    return f'=== {script if script.endswith(".py") else ""} {" ".join(arguments)}, scale {scale}\n' + '\n'.join(line[:300] for line in lines[-40:]) + f'\n({time.monotonic() - began:.0f} s, ended with {code})'


with ThreadPoolExecutor(2) as pool:                      # each has a window of its own, and none needs the keyboard
    for said in pool.map(run, jobs):
        print(said, flush=True)
