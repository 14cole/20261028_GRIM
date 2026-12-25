"""A crash that comes once in many hours, hunted: GRIM used at random under cdb with every freed block of memory overwritten at once.

    hunt.py CHECKOUT [ROUNDS] [SECONDS]

Two runs at a time with seeds by lot: one as always, one in which only a background thread collects Python's garbage, twenty times a second. Python fills what it
frees (PYTHONMALLOC=debug), and on Windows so does the heap (gflags, normal page heap). Whatever still uses it then crashes at once instead of now and then.
"""
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
rounds, seconds = int(sys.argv[2]) if len(sys.argv) > 2 else 6, int(sys.argv[3]) if len(sys.argv) > 3 else 240
tools = Path(r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64')
under = [str(tools / 'cdb.exe'), '-g', '-G', '-o', '-c', '.echo NATIVE STACK; r; kn 90; .echo ALL THREADS; ~*kn 30; .echo END OF STACKS; gn; q'] if (tools / 'cdb.exe').exists() else []
if (tools / 'gflags.exe').exists():
    said = subprocess.run([str(tools / 'gflags.exe'), '/p', '/enable', Path(sys.executable).name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    print('gflags:', said.returncode, ' '.join(said.stdout.split())[:300], flush=True)
print('cdb:', under[0] if under else 'not on this machine', flush=True)
lot, bad = random.SystemRandom(), 0
for _ in range(rounds):
    running = []
    for collect in ('', '.05'):
        seed, out = lot.randrange(1000, 999999), Path(tempfile.mkdtemp())
        env = dict(os.environ, RANDOM_USE_INSIDE=str(out / 'actions.txt'), PYTHONIOENCODING='utf-8', PYTHONFAULTHANDLER='1', PYTHONMALLOC='debug', MALLOC_PERTURB_='165', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen')
        if collect:
            env['COLLECT_IN_THREAD'] = collect
        (out / 'results').mkdir()
        log = open(out / 'log.txt', 'w', encoding='utf-8', errors='replace')
        running.append((seed, collect, out, log, time.monotonic(), subprocess.Popen([*under, sys.executable, '-W', 'default', str(HERE.parent.parent / 'checks' / 'random_use.py'), str(tree), str(out / 'results'), str(seed), str(seconds)],
                                                                                   env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)))
    for seed, collect, out, log, began, process in running:
        try:
            process.wait(timeout=max(5, seconds * 2 + 150 - (time.monotonic() - began))); late = False
        except subprocess.TimeoutExpired:
            process.kill(); late = True
        log.close()
        text = (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
        summary = [line for line in text.splitlines() if re.match(r'random_\d+: ', line)]
        crashed = not summary
        bad += crashed
        print(f"===== seed {seed}{', collected in a thread' if collect else ''}: ended with {process.returncode}{', TOO LATE' if late else ''} after {time.monotonic() - began:.0f} s. " + '\n'.join(summary), flush=True)
        if crashed or 'NATIVE STACK' in text.replace('.echo NATIVE STACK', ''):
            lines = [line for line in text.splitlines() if not line.startswith(('ModLoad', 'findfont')) and 'propagateSizeHints' not in line]
            start = next((k for k, line in enumerate(lines) if ('NATIVE STACK' in line and '.echo' not in line) or 'fatal' in line.lower()), max(len(lines) - 80, 0))
            print('\n'.join(line[:220] for line in lines[max(start - 6, 0):start + 260]))
            print('--- last actions\n   ' + '\n   '.join((out / 'actions.txt').read_text(encoding='utf-8', errors='replace').splitlines()[-20:]), flush=True)
print(f'\n{2 * rounds} runs of {seconds} s, {bad} of them ended early')
sys.exit(bool(bad))
