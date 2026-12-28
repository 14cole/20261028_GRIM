"""UPD-156 on Windows: the fields of the PO solver and of the round-body solver, against those of main. on_windows_fields.py CHECKOUT"""
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
tree, work, started = Path(sys.argv[1]).resolve(), Path(tempfile.mkdtemp()), time.monotonic()
fields, checkout = HERE.parent / 'solver_speed' / 'same_fields.py', HERE.parents[1] / 'checks' / 'checkout.py'
print(subprocess.run([sys.executable, str(checkout), str(work / 'main'), 'main'], capture_output=True, text=True).stdout[-200:], flush=True)


def solve(version, folder, kind):
    began = time.monotonic()
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    done = subprocess.run([sys.executable, '-W', 'ignore', str(fields), 'solve', str(folder), str(work / version / kind), kind], env=env,
                          capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=2000)
    print(f'--- {version} {kind}: {time.monotonic() - began:.0f} s, ended with {done.returncode}\n' + '\n'.join((done.stdout + done.stderr).splitlines()[-3:]), flush=True)


with ThreadPoolExecutor(2) as together:
    slow = together.submit(solve, 'old', work / 'main', 'po')
    rest = together.submit(lambda: [solve('old', work / 'main', 'bor'), solve('new', tree, 'bor'), solve('new', tree, 'po')])
    slow.result(), rest.result()
wrong = 0
for kind, most in (('po', 1e-12), ('bor', 1e-8)):
    said = subprocess.run([sys.executable, str(fields), 'compare', str(work / 'old' / kind), str(work / 'new' / kind)], capture_output=True, text=True).stdout
    print(f'=== {kind}\n' + '\n'.join(said.splitlines()[:12] + said.splitlines()[-1:]), flush=True)
    apart = float(said.split('the largest difference')[1].split()[0])
    wrong += not apart < most or 'missing' in said
    print('right' if apart < most and 'missing' not in said else 'WRONG', kind, apart, flush=True)
print(f'ALL IN {time.monotonic() - started:.0f} s: {2 - wrong} right, {wrong} wrong', flush=True)
