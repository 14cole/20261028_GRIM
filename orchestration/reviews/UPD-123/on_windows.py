"""The checks of UPD-123 and 124 on Windows, one after the other, each alone on the screen (1920 x 1080), with pictures at 150 percent.

    on_windows.py CHECKOUT

The older vehicles are saved by the version before, in a checkout of its own.
"""
import base64
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CHECKS, work, started = HERE.parent.parent / 'checks', Path(tempfile.mkdtemp()), time.monotonic()
BEFORE = '34129871faf98b89b31e30d9ec12633671d5ec0a'
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
noise = 'propagateSizeHints', 'findfont', 'plugin does not support', 'QFont::fromString', 'setPointSize'
counts = [0, 0]


def run(script, *more, version=tree, scale='1', always=False, limit=240):
    """Run a script of this folder and print what is not simply right."""
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_SCALE_FACTOR=scale, QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
               PYTHONPATH=os.pathsep.join(map(str, (CHECKS, version, version / 'tools/GHOST'))))
    began, out = time.monotonic(), work / f'{Path(script).stem}_{len(list(work.iterdir()))}'
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *([] if script == 'round_skin.py' else [str(version)] if script in ('rocket_files.py', 'pc_files.py') else [str(version), str(out)]), *map(str, more)],
                              cwd=tempfile.mkdtemp(), env=env, timeout=limit, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = done.stdout, done.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
    right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
    counts[0] += right; counts[1] += wrong
    print(f'=== {script} {" ".join(Path(str(each)).name for each in more)}, scale {scale}: {right} right, {wrong} wrong ({time.monotonic() - began:.0f} s, ended with {ended})')
    print('\n'.join(line[:420] for line in lines[-70:] if always or not line.startswith('right')), flush=True)
    return out


def picture(path):
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImage
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    if not path.is_file() or not QImage(str(path)).save(buffer, 'JPG', 82):
        print('no picture', path.name)
        return
    text = base64.b64encode(bytes(data)).decode()
    print('PICTURE', path.name)
    print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)


files, older, before = work / 'rocket_files', work / 'older_files', work / 'before'
run('rocket_files.py', files)
run('copies.py', always=True)
run('more_copies.py', always=True)
run('edge_on.py', always=True)
run('round_skin.py')
run('round_copies.py')
run('round_lines.py')
run('round_shadow.py')
run('same_names.py')
run('csv_cases.py')
run('window_cases.py')
run('drop.py', files)
run('drop_names.py', files)
subprocess.run([sys.executable, str(CHECKS / 'checkout.py'), str(before), f'commit:{BEFORE}'], cwd=HERE.parents[2], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
run('older.py', 'make', older, version=before)
run('older.py', 'open', older, always=True)
for scale in '1', '1.5':
    out = run('rocket_window.py', files, 1260, 660, scale=scale)
for name in '3_inlet_empty', '4_latches', '6_page_piece', '6_page_point', '7_built':
    picture(out / f'{name}_1260.png')
# The files for the check on a real PC, made again here: how far are the expected numbers from those of Linux?
run('pc_files.py', work / 'pc', limit=600)
import numpy as np
for name in 'expected.npz', 'expected_po.npz':
    if (work / 'pc' / name).is_file() and (HERE / 'pc' / name).is_file():
        here, there = np.load(work / 'pc' / name), np.load(HERE / 'pc' / name)
        print(f'{name}: off by {np.abs(here["field"] - there["field"]).max() / np.abs(there["field"]).max():.1e} of the strongest value from Linux')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
