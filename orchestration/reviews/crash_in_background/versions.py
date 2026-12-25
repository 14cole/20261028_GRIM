"""The crash with the PySide6 that the checkout asks for (it is installed already): the smallest program, then GRIM's own window.

    versions.py CHECKOUT

Prints how many runs crashed, and ends with 0 whatever they did: with 6.12.0 they crash, with 6.11.1 they must not.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
env = dict(os.environ, PYTHONMALLOC='debug', PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', QT_QPA_PLATFORM='offscreen', OPENBLAS_NUM_THREADS='1')
print(subprocess.run([sys.executable, '-c', 'import sys, PySide6; print("Python", sys.version.split()[0], "PySide6", PySide6.__version__)'], capture_output=True, text=True).stdout.strip(), flush=True)


def run(title, script, *arguments, **more):
    done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *arguments], env=dict(env, **more), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    lines = [line for line in done.stdout.splitlines() if re.search(r'no crash|CRASHED|closed after|Fatal|fatal|runs crashed', line)]
    print(f'=== {title}: ended with {done.returncode & 0xFFFFFFFF:#x}\n   ' + '\n   '.join(line[:200] for line in lines[-9:]), flush=True)


for order in ('row', 'nested'):
    run(f'another thread collects without pause, {order}', 'without_pause.py', order, '40')
run("GRIM's window, collecting after 60 new objects", 'close_while_loading.py', str(tree), '8', '60', '4', COLLECT_AFTER='60')
run("GRIM's window, collecting as always", 'close_while_loading.py', str(tree), '4', '120', '4')
