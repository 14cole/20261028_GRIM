"""UPD-078 on Windows: the real color window at 100 and 150 percent, and the walks of colors_and_eyes.py with my corrected model.

    color_window.py CHECKOUT
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name == 'nt':
    subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
           PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
bad = 0
for scale, script, *arguments in (('1', 'real_color_window.py'), ('1.5', 'real_color_window.py'), ('1', 'colors_and_eyes.py', 'lot', '80', '21'), ('1', 'colors_and_eyes.py', 'lot', '80', '22'),
                                  ('1.5', 'colors_and_eyes.py', 'lot', '80', '23'), ('1', 'forgotten.py')):
    print(f"=== {script} {' '.join(arguments)}, scale {scale}", flush=True)
    began = time.monotonic()
    try:
        run = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / script), *arguments], cwd=tree / 'tools/GHOST', env=dict(env, QT_SCALE_FACTOR=scale, WORK=tempfile.mkdtemp()), timeout=300, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text = run.stdout
    except subprocess.TimeoutExpired as late:
        text = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or ''
        text += '\nnothing more after five minutes'
    fine = 'ALL RIGHT' in text
    bad += not fine
    print('\n'.join(line[:420] for line in text.splitlines()[-30:] if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line), f"\n({time.monotonic() - began:.0f} s){'' if fine else '  LOOK HERE'}", flush=True)
print('every part is right' if not bad else f'{bad} parts to look at')
sys.exit(bool(bad))
