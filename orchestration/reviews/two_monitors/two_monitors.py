"""GRIM's window is dragged from one monitor to another with a different scaling, with every tab opened before.

    two_monitors.py CHECKOUT [--without-freddy]

The monitors are simulated by Qt's platform without a display: 100 percent, 150 percent and 200 percent, as Windows reports them. The window is moved in a
process of its own, once with all tabs opened and once with all but FREDDY's. In the FREDDY tab a panel has an attribute with the name of a function of Qt,
metric(). Qt asks for it when the scaling changes, and PySide6 calls the attribute.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if not os.environ.get('TWO_MONITORS'):
    print(subprocess.run([sys.executable, '-c', 'import sys, PySide6; print("Python", sys.version.split()[0], "PySide6", PySide6.__version__)'], capture_output=True, text=True).stdout.strip(), flush=True)
    wrong = 0
    for title, more in (('all tabs but FREDDY opened', ['--without-freddy']), ('all tabs opened', [])):
        done = subprocess.run([sys.executable, '-W', 'ignore', __file__, sys.argv[1], *more], env=dict(os.environ, TWO_MONITORS='1', PYTHONIOENCODING='utf-8'), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        lines = [line for line in done.stdout.splitlines() if 'propagateSize' not in line and 'Extension modules' not in line]
        right = done.returncode == 0 and any(line.startswith('all moves done') for line in lines)
        wrong += not right
        print(f'{"right" if right else "WRONG"} {title}: ended with {done.returncode & 0xFFFFFFFF:#x}\n   ' + '\n   '.join(line[:220] for line in lines[-14:]), flush=True)
    print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
    sys.exit(bool(wrong))

os.environ.setdefault('MPLBACKEND', 'Agg')
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'checks')]
skip = 'FREDDY' if '--without-freddy' in sys.argv else None
sys.argv[1:] = [sys.argv[1], tempfile.mkdtemp()]
from probe_kit import Probe

p = Probe('monitors', paths=('tools/GHOST', 'tools/FREDDY'), limit=240)
screens = [dict(name=name, x=1800 * k, y=0, width=1800, height=1100, logicalDpi=dpi, logicalBaseDpi=96, dpr=1) for k, (name, dpi) in enumerate((('100 percent', 96), ('150 percent', 144), ('200 percent', 192)))]
(p.work / 'screens.json').write_text(json.dumps(dict(synchronousWindowSystemEvents=True, screens=screens)))
os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=screens.json'         # the working folder is p.work; a path with a drive letter would end at its colon
app = p.app()
from PySide6.QtCore import QPoint

said = []
sys.excepthook = lambda kind, error, trace: said.append(f'{kind.__name__}: {error}')
w = p.window()
w.resize(1100, 700)
app.processEvents()
print('monitors:', ', '.join(f'{s.name()} (scale {s.devicePixelRatio():g})' for s in app.screens()), flush=True)
for i in range(w.main_tabs.count()):
    if w.main_tabs.tabText(i) != skip:
        w.main_tabs.setCurrentIndex(i)
        app.processEvents()
order = {s.name(): s for s in app.screens()}
for name in ('150 percent', '100 percent', '200 percent', '150 percent', '100 percent'):
    w.windowHandle().setScreen(order[name])
    w.move(order[name].geometry().topLeft() + QPoint(30, 30))
    for _ in range(3):
        app.processEvents()
    print(f'on the monitor with {w.screen().name()}; Python errors so far: {len(said)}', flush=True)
    for i in range(w.main_tabs.count()):
        if w.main_tabs.tabText(i) != skip:
            w.main_tabs.setCurrentIndex(i)
            app.processEvents()
print('all moves done;', len(said), 'errors', sorted(set(said))[:3], flush=True)
sys.stdout.flush()
os._exit(1 if said else 0)
