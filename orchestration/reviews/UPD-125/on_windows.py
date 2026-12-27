"""The checks of UPD-125 on Windows, one after the other: on_windows.py CHECKOUT"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CHECKS, work, started = HERE.parent.parent / 'checks', Path(tempfile.mkdtemp()), time.monotonic()
noise = 'propagateSizeHints', 'findfont', 'plugin does not support', 'QFont::fromString', 'setPointSize'
counts = [0, 0]


def run(script, *more, limit=400):
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
               PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    began = time.monotonic()
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *map(str, more)], cwd=tempfile.mkdtemp(), env=env, timeout=limit,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = done.stdout, done.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
    right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
    counts[0] += right
    counts[1] += wrong
    print(f'=== {script}: {right} right, {wrong} wrong ({time.monotonic() - began:.0f} s, ended with {ended})')
    print('\n'.join(line[:600] for line in lines[-80:]), flush=True)


run('groove_files.py', work / 'grooves')
run('two_files.py', work / 'grooves', work / 'two')
run('silent_part.py', tree, work / 'silent')
run('round_bodies.py', tree, work / 'round')
run('window_route.py', tree, work / 'route', work / 'grooves')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
