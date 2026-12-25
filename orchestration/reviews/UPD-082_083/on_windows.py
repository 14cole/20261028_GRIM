"""UPD-082 and 083 on Windows: at_once.py and symmetric.py with other bodies, against today's main.

    on_windows.py CHECKOUT
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
old = Path(tempfile.mkdtemp()) / 'main'
print(subprocess.run([sys.executable, str(HERE.parent.parent / 'checks' / 'checkout.py'), str(old), 'main'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout[-300:], flush=True)
bad = 0
for script, *arguments in (('at_once.py', str(tree), str(old), 'small,resonant,mistakes', '23', '4'), ('symmetric.py', str(tree), str(old), '40', '33', '4')):
    print(f'=== {script}', flush=True)
    run = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *arguments], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', timeout=1500)
    print('\n'.join(line[:420] for line in run.stdout.splitlines()[-75:]), f'\n(ended with {run.returncode})', flush=True)
    bad += 'ALL RIGHT' not in run.stdout
print('every part is right' if not bad else f'{bad} parts to look at')
sys.exit(bool(bad))
