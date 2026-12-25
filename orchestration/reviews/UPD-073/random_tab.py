"""Random use of the PO Solver tab alone, for the Windows run: three seeds, 150 seconds each, side by side.

    random_tab.py CHECKOUT [SECONDS]
"""
import subprocess
import sys
import tempfile
from pathlib import Path

script = Path(__file__).resolve().parents[2] / 'checks/random_use.py'
seconds = sys.argv[2] if len(sys.argv) > 2 else '150'
runs = {seed: subprocess.Popen([sys.executable, '-W', 'default', str(script), str(Path(sys.argv[1]).resolve()), tempfile.mkdtemp(), str(seed), seconds, 'PO Solver'], cwd=script.parent,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace') for seed in (73, 74, 75)}
for seed, run in runs.items():
    text = run.communicate()[0]
    print(f'=== seed {seed}, ended with {run.returncode}')
    print('\n'.join(line[:300] for line in text.splitlines()[-14:] if line.strip()), flush=True)
sys.exit(any(run.returncode for run in runs.values()))
