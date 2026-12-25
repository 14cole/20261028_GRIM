"""collect_elsewhere.py on Windows, in real windows: which way of freeing a dialog's class ends the program?

    on_windows.py CHECKOUT
"""
import os
import subprocess
import sys
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen')
seconds, waiting = '150', ['dialog', 'plain', 'dialog', 'kept', 'here', 'dialog', 'plain', 'kept']
while waiting:
    pair, waiting = waiting[:2], waiting[2:]
    running = [(part, subprocess.Popen([sys.executable, '-W', 'ignore', str(HERE / 'collect_elsewhere.py'), str(tree), part, seconds], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')) for part in pair]
    for part, process in running:
        text = process.communicate(timeout=600)[0]
        lines = [line for line in text.splitlines() if 'propagateSizeHints' not in line and 'findfont' not in line and line.strip()]
        print(f'=== {part}: ended with {process.returncode & 0xFFFFFFFF:#x}\n' + '\n'.join(line[:200] for line in lines[-(2 if not process.returncode else 45):]), flush=True)
