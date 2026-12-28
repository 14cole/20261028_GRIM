"""The GHOST part of pc_check.py with other seeds, for GitHub's Windows machines: ghost_again.py CHECKOUT"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for seed in 1, 2, 3:
    print(f'##### seed {seed}', flush=True)
    subprocess.run([sys.executable, str(HERE / 'pc_check.py'), sys.argv[1], 'ghost'], env=dict(os.environ, SEED=str(seed)))
    for line in (HERE / 'results/texts/ghost.txt').read_text(encoding='utf-8', errors='replace').splitlines():
        if not line.startswith(('right', '---', '===')):
            print('   |', line[:200], flush=True)
