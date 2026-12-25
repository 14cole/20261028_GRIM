"""The whole application used at random, on three simulated monitors of 100, 150 and 200 percent.

    random_monitors.py CHECKOUT [SECONDS] [SEED,SEED]

The random runs of the Windows workflow use the real display, which has only one monitor. With Python 3.11, PySide6 ends GRIM when an attribute
hides a function that Qt calls for the new scaling, so a run that ends early shows such a name. Three runs go side by side.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

tree, checks = Path(sys.argv[1]).resolve(), Path(__file__).resolve().parents[2] / 'checks'
seconds, seeds = sys.argv[2] if len(sys.argv) > 2 else '420', (sys.argv[3] if len(sys.argv) > 3 else '871,872,873').split(',')
runs = {}
for seed in seeds:
    out = Path(tempfile.mkdtemp())
    log = open(out / 'said.txt', 'w+', encoding='utf-8', errors='replace')
    runs[seed] = log, subprocess.Popen([sys.executable, '-W', 'default', str(checks / 'random_use.py'), str(tree), str(out), seed, seconds], cwd=checks, stdout=log, stderr=log,
                                       env=dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONIOENCODING='utf-8'))
wrong = 0
for seed, (log, run) in runs.items():
    code = run.wait() & 0xFFFFFFFF
    log.seek(0)
    said = log.read()
    line = next((line for line in said.splitlines() if ' actions in ' in line), 'ended early')
    moved = int((re.search(r'\bmonitor (\d+)', said) or [0, 0])[1])
    good = code == 0 and ' 0 different errors' in line and moved > 0
    wrong += not good
    print(f'{"right" if good else "WRONG"} seed {seed}: ended with {code:#x}, {moved} times to another monitor. {line}', flush=True)
    if not good:
        print('   ' + '\n   '.join(said.splitlines()[-60:]), flush=True)
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
