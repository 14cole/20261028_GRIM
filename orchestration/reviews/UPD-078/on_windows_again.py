"""The revised UPD-078 on Windows, together with all other updates: a forgotten coating, the color window, a walk through colors and blocks, and Join of
files that the solver computed in two azimuth numberings.

    on_windows_again.py CHECKOUT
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
for script, *arguments in (('forgotten.py',), ('real_color_window.py',), ('colors_and_eyes.py', 'lot', '150', '41'), ('colors_and_eyes.py', 'lot', '150', '42'), ('../UPD-079_to_081/solver_files.py', str(tree)), ('../UPD-084/buttons.py',)):
    print(f'=== {script} {" ".join(arguments[:0] if arguments and arguments[0] == str(tree) else arguments)}', flush=True)
    run = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *arguments], cwd=tree, env=dict(env, WORK=tempfile.mkdtemp()), timeout=900, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    print('\n'.join(line[:420] for line in run.stdout.splitlines()[-40:] if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line), f'\n(ended with {run.returncode})', flush=True)
    bad += bool(run.returncode)
print('every part is right' if not bad else f'{bad} parts to look at')
sys.exit(bool(bad))
