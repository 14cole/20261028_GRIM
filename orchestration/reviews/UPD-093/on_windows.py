"""The scripts of UPD-093 and UPD-096 on Windows with real windows and real fonts, on a screen of 1920 x 1080.

    on_windows.py CHECKOUT

exact_picture.py, speed.py and too_many.py of this folder at two scalings, ../UPD-096/choose.py, and the tests of both tabs with a real screen.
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
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', TREE=str(tree),
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
jobs = [('1', ('exact_picture.py', '1', '4')), ('1', ('exact_picture.py', '3', '4')), ('1.5', ('exact_picture.py', '3', '3')), ('1', ('too_many.py',)),
        ('1', ('../UPD-096/choose.py',)), ('1.5', ('../UPD-096/choose.py',)), ('1', ('speed.py', '1,3,6')),
        ('1', ('-m', 'unittest', 'tests.test_po_solver')), ('1', ('-m', 'unittest', 'tests.test_assembly_grim'))]


def run(job):
    scale, (script, *arguments) = job
    began, work = time.monotonic(), tempfile.mkdtemp()
    command = [str((HERE / script).resolve())] if script.endswith('.py') else [script]
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', *command, *arguments], cwd=tree / 'tools/GHOST', env=dict(env, WORK=work, QT_SCALE_FACTOR=scale), timeout=1500,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, code = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, code = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing after 25 minutes'
    lines = [line for line in text.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
    return f'=== {script if script.endswith(".py") else ""} {" ".join(arguments)}, scale {scale}\n' + '\n'.join(line[:460] for line in lines[-60:]) + f'\n({time.monotonic() - began:.0f} s, ended with {code})'


with ThreadPoolExecutor(2) as pool:                      # each has a window of its own, and none needs the keyboard
    for said in pool.map(run, jobs):
        print(said, flush=True)
