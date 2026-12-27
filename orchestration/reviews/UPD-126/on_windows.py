"""The checks of the I/Q legend (UPD-126) on Windows, one after the other: on_windows.py CHECKOUT"""
import base64
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CHECKS, work, started = HERE.parents[1] / 'checks', Path(tempfile.mkdtemp()), time.monotonic()
noise = 'propagateSizeHints', 'findfont', 'plugin does not support', 'QFont::fromString', 'setPointSize', 'constrained_layout not applied', 'super().draw()'
counts = [0, 0]
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)


def run(script, *more, scale='1', limit=600):
    out, temp = work / f'{Path(script).stem}_{len(list(work.iterdir()))}', Path(tempfile.mkdtemp())
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_SCALE_FACTOR=scale, QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', WORK=str(temp),
               PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    began = time.monotonic()
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), str(out), *map(str, more)], cwd=tempfile.mkdtemp(), env=env, timeout=limit,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = done.stdout, done.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
    right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
    counts[0] += right
    counts[1] += wrong
    print(f'=== {script} {" ".join(map(str, more))}, scale {scale}: {right} right, {wrong} wrong ({time.monotonic() - began:.0f} s, ended with {ended})')
    print('\n'.join(line[:420] for line in lines[-120:]), flush=True)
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
    print('PICTURE', path.name.encode('ascii', 'replace').decode().replace('?', '-').replace('.png', '.jpg'))
    print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)


run('../PC_27f42d0b/iq_views.py', 1500, 900)
run('../PC_27f42d0b/iq_views.py', 1900, 1000)
out = run('legend_cases.py')
for name in 'one_body_long_names_repeated_runs', 'two_bodies_long_names_repeated_runs', 'held_16_cuts', 'linked_1500_x_900_IQ_overlay_A__B', 'slide_IQ_repeated_runs', 'export_IQ_repeated_runs':
    picture(out / f'{name}.png')
run('legend_cases.py', 'names', 'sizes', scale='1.5')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
