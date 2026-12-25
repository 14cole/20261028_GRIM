"""UPD-062 on Windows with real windows and real fonts, on a screen of 1920 x 1080 at 100 and at 150 percent.

    on_windows.py CHECKOUT

The other jobs run without a screen ("offscreen"), and there Windows gives Qt no fonts: every letter is a wide box. This sets the runner's
screen to 1920 x 1080, then runs any_size.py, title_widths.py, report_pictures.py, ../windows_two_points/low_window.py and the project's own test_plot_window with
real windows.
"""
import ctypes
import os
import subprocess
import sys
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name == 'nt':
    done = subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True, text=True)
    print('screen:', ctypes.windll.user32.GetSystemMetrics(0), 'x', ctypes.windll.user32.GetSystemMetrics(1), done.stderr.strip()[:200], flush=True)
for scale in ('1', '1.5'):
    env = dict(os.environ, QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', QT_SCALE_FACTOR=scale, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
               PYTHONPATH=os.pathsep.join(map(str, (tree, tree / 'tools/GHOST', HERE.parent / 'UPD-024_to_028'))))
    for what, command in (('any_size.py', [str(HERE / 'any_size.py')]), ('title_widths.py', [str(HERE / 'title_widths.py'), '29']),
                          ('report_pictures.py', [str(HERE / 'report_pictures.py')]),
                          ('low_window.py', [str(HERE.parent / 'windows_two_points/low_window.py')]),
                          ('test_plot_window', ['-m', 'unittest', 'GRIM_Backend.tests.test_plot_window'])):
        print(f'=== {what}, scale {scale}', flush=True)
        run = subprocess.run([sys.executable, '-W', 'ignore', *command], cwd=tree, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        lines = [line for line in run.stdout.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
        print('\n'.join(line[:600] for line in lines[-25:]), flush=True)
