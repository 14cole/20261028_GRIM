"""UPD-075 to 077 on Windows: the operations and Align against plain arithmetic, and the window with real fonts.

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
for script, *arguments in ((HERE / 'channels.py', str(tree), '9000', '7'), (HERE / 'align.py', str(tree), '30000', '7'), (HERE / 'memory.py', str(tree)), (HERE / 'window_actions.py',), (HERE.parent / 'UPD-066/color_scale.py',),
                           (HERE.parent / 'UPD-066/several_panels.py',), (HERE.parent / 'plotting_three_points/opposite_v.py',)):
    print(f'=== {script.name}', flush=True)
    run = subprocess.run([sys.executable, '-W', 'ignore', str(script), *arguments], cwd=tree, env=dict(env, WORK=tempfile.mkdtemp()), timeout=900, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    print('\n'.join(line[:420] for line in run.stdout.splitlines()[-40:] if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line), f'\n(ended with {run.returncode})', flush=True)
    bad += bool(run.returncode)
print('every part is right' if not bad else f'{bad} parts to look at')
sys.exit(bool(bad))
