"""GRIM used at random while only a background thread collects Python's garbage, twice a second. What the collector must not free there shows soon.

    often.py CHECKOUT [SEED,SEED...] [SECONDS]

On Windows each run stands under cdb, if the machine has it, which prints the native call stack of a crash. Two runs at a time.
"""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
seeds = [int(s) for s in (sys.argv[2] if len(sys.argv) > 2 else '901,902,903,904,905,906').split(',')]
seconds = sys.argv[3] if len(sys.argv) > 3 else '240'
cdb = Path(r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe')
under = [str(cdb), '-g', '-G', '-o', '-c', '.echo NATIVE STACK; r; kn 70; .echo ALL THREADS; ~*kn 30; .echo END OF STACKS; gn; q'] if cdb.exists() else []
print('cdb:', cdb if under else 'not on this machine', flush=True)
running, waiting, bad = [], list(seeds), 0
while waiting or running:
    while waiting and len(running) < 2:
        seed = waiting.pop(0)
        out = Path(tempfile.mkdtemp())
        env = dict(os.environ, COLLECT_IN_THREAD='.5', RANDOM_USE_INSIDE=str(out / 'actions.txt'), PYTHONIOENCODING='utf-8', PYTHONFAULTHANDLER='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen')
        log = open(out / 'log.txt', 'w+', encoding='utf-8', errors='replace')
        running.append((seed, out, log, time.monotonic(), subprocess.Popen([*under, sys.executable, '-W', 'default', str(HERE.parent.parent / 'checks' / 'random_use.py'), str(tree), str(out / 'results'), str(seed), seconds],
                                                                          env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)))
        (out / 'results').mkdir(exist_ok=True)
    time.sleep(1)
    for one in list(running):
        seed, out, log, began, process = one
        late = time.monotonic() - began > float(seconds) * 2 + 200
        if process.poll() is None and not late:
            continue
        if late:
            process.kill()
        running.remove(one)
        log.close()
        text = (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
        summary = [line for line in text.splitlines() if re.match(r'random_\d+: ', line)]
        crashed = not summary
        bad += crashed
        print(f"\n===== seed {seed}: {'stopped after ' if crashed else ''}{time.monotonic() - began:.0f} s, ended with {process.returncode}{', TOO LATE' if late else ''}\n" + '\n'.join(summary), flush=True)
        if crashed:
            lines = [line for line in text.splitlines() if not line.startswith(('ModLoad', 'findfont')) and 'propagateSizeHints' not in line]
            start = next((k for k, line in enumerate(lines) if 'NATIVE STACK' in line or 'fatal' in line.lower() or 'Fatal' in line), max(len(lines) - 80, 0))
            print('\n'.join(line[:220] for line in lines[max(start - 6, 0):start + 260]))
            print('--- last actions\n   ' + '\n   '.join((out / 'actions.txt').read_text(encoding='utf-8', errors='replace').splitlines()[-20:]), flush=True)
print(f'\n{len(seeds)} runs, {bad} of them ended early')
sys.exit(bool(bad))
