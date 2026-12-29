"""The cell at the mouse pointer on a Windows runner, with pictures in the log: on_windows.py CHECKOUT"""
import base64
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if os.environ.get('GITHUB_ACTIONS') != 'true':
    sys.exit('Only for a Windows runner of GitHub: it sets the size of the screen and moves the real mouse.')
HERE, tree, started = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), time.monotonic()
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True)
print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), flush=True)
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QImage


def picture(path):
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    QImage(str(path)).save(buffer, 'PNG')
    text = base64.b64encode(bytes(data)).decode()
    print('PICTURE', path.name)
    print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)


counts = [0, 0]
for mode in ('light', 'dark'):          # of Windows itself
    if mode == 'dark':
        for name in ('AppsUseLightTheme', 'SystemUsesLightTheme'):
            subprocess.run(['reg', 'add', r'HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize', '/v', name, '/t', 'REG_DWORD', '/d', '0', '/f'], capture_output=True)
    out = Path(tempfile.mkdtemp()) / 'out'
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows', AT_MOST='500',
               PYTHONPATH=os.pathsep.join(map(str, (HERE.parents[1] / 'checks', tree, tree / 'tools/GHOST'))))
    done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / 'hover_cells.py'), str(tree), str(out), *sys.argv[2:], 'rules'], cwd=tempfile.mkdtemp(), env=env, timeout=600,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    right, wrong = sum(line.startswith(('right', 'same')) for line in lines), sum(line.startswith('WRONG') for line in lines)
    counts[0] += right; counts[1] += wrong
    print(f'=== Windows in {mode} mode: {right} right, {wrong} wrong, ended with {done.returncode}')
    print('\n'.join(line[:400] for line in lines[-120:]), flush=True)
    for path in sorted(out.glob('*.png')):
        print('mode', mode); picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
