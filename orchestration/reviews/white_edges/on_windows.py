"""The edges of all plots on a real Windows screen at 125, 150 and 175 percent, and the project's own test: on_windows.py CHECKOUT

on_screen.py reads the points of the screen itself, look.py asks Qt for pictures. The screen gets the largest resolution there is, up to 3840 points wide."""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name == 'nt':                                          # this function of real_scaling.py alone, because the file itself is a script
    source = (HERE.parent / 'two_monitors' / 'real_scaling.py').read_text(encoding='utf-8')
    room = {'ctypes': ctypes}
    exec(source[source.index('def largest_resolution'):source.index("if sys.argv[1] == '--scale'")], room)
    print('screen:', room['largest_resolution'](), flush=True)
    time.sleep(3)
    print('now', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), flush=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', PYTHONPATH=str(tree))
for command in (*([str(HERE / script), str(tree), scale] for script in ('on_screen.py', 'look.py') for scale in ('1.25', '1.5', '1.75')), ['-m', 'unittest', '-v', 'GRIM_Backend.tests.test_plot_edges']):
    began = time.monotonic()
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', *command], cwd=tree, env=env, timeout=600, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, code = run.stdout, run.returncode
    except subprocess.TimeoutExpired as late:
        text, code = str(late.stdout or ''), 'nothing after ten minutes'
    lines = [line for line in text.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
    print(f'=== {" ".join(Path(part).name for part in command)}', *(line[:300] for line in lines[-30:]), f'({time.monotonic() - began:.0f} s, ended with {code})', sep='\n', flush=True)
