"""UPD-084 on Windows: the merge policies against the definition of a direction, and by their buttons in the window with real fonts.

    on_windows.py CHECKOUT
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
bad = 0
for script, *arguments in (('merge_policies.py', str(tree), '8000', '7'), ('buttons.py',), ('../UPD-079_to_081/overlap_join.py', str(tree), '3000', '8'), ('../UPD-079_to_081/buttons.py',)):
    print(f'=== {script}', flush=True)
    run = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *arguments], cwd=tree, env=dict(env, WORK=tempfile.mkdtemp()), timeout=900, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    print('\n'.join(line[:420] for line in run.stdout.splitlines()[-40:] if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line), f'\n(ended with {run.returncode})', flush=True)
    bad += bool(run.returncode)
print('every part is right' if not bad else f'{bad} parts to look at')
sys.exit(bool(bad))
