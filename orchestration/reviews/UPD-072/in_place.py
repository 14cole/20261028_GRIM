"""Does PySide6 still start after an update in place, as Setup_GRIM.bat makes it in an existing .venv?

    python in_place.py [CHECKOUT] [OLD [NEW]]        (default 6.12.0 and 6.12.1; the checkout is not used)

Makes real environments beside each other in a temporary folder and installs into them with pip:
  old       the old version, fresh
  new       the new version, fresh
  updated   the old version, then the new one over it, as `pip install -r requirements.txt` does
  repaired  the updated one after `pip install --force-reinstall --no-deps` of the package that lost the files
  removed   the old version, then its packages taken out, then the new one
For each it says whether PySide6/__init__.py is there, whether QtWidgets and the version load, as Matplotlib needs them,
and how many references to None 1000 calls of setText lose. Downloads about 250 MB per version once (pip keeps them), and needs 1.5 GB for a while.
"""
import pathlib, platform, shutil, subprocess, sys, tempfile, time

given = [value for value in sys.argv[1:] if value[0].isdigit()]
OLD, NEW = (given + ['6.12.0', '6.12.1'][len(given):])[:2]
LOOK = r"""
import os, pathlib, site, sys
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
folder = next(p for p in map(pathlib.Path, site.getsitepackages()) if (p / 'PySide6').is_dir()) / 'PySide6'
there = (folder / '__init__.py').is_file()
try:
    from PySide6 import QtCore, QtWidgets, __version__        # Matplotlib asks for the version too
    app = QtWidgets.QApplication([])
    label = QtWidgets.QLabel()
    label.setText('x')
    before = sys.getrefcount(None)
    for _ in range(1000):
        label.setText('x')
    lost = before - sys.getrefcount(None)
    said = f'loads as {QtCore.qVersion()}, 1000 calls of setText lose {lost} references to None'
except Exception as error:
    said = f'DOES NOT LOAD: {type(error).__name__}: {error}'
print('__init__.py is there' if there else '__init__.py IS MISSING', '-', said, flush=True)
os._exit(0)
"""


def run(*command):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if done.returncode:
        print(done.stdout[-1500:], done.stderr[-1500:], flush=True)
        raise SystemExit(f'failed: {command[1:]}')
    return done.stdout


def main():
    base = pathlib.Path(tempfile.mkdtemp(prefix='pyside_in_place_'))
    print(platform.platform(), 'Python', platform.python_version(), flush=True)
    try:
        def environment(name, *steps):
            started = time.time()
            folder = base / name
            run(sys.executable, '-m', 'venv', folder)
            python = folder / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
            for step in steps:
                run(python, '-m', 'pip', '--disable-pip-version-check', *step)
            pip = run(python, '-m', 'pip', '--disable-pip-version-check', '--version').split()[1]
            said = run(python, '-I', '-c', LOOK).strip()
            print(f'{name:9s} {said}  (pip {pip}, {time.time() - started:.0f} s)', flush=True)
            shutil.rmtree(folder, ignore_errors=True)
        old, new = (('install', '--quiet', f'PySide6=={version}') for version in (OLD, NEW))
        parts = ('PySide6', 'PySide6_Essentials', 'PySide6_Addons', 'PySide6_WebEngine', 'PySide6_Pdf', 'shiboken6')
        environment('old', old)
        environment('new', new)
        environment('updated', old, new)
        environment('repaired', old, new, ('install', '--quiet', '--force-reinstall', '--no-deps', f'PySide6_Essentials=={NEW}'))
        environment('removed', old, ('uninstall', '--quiet', '-y', *parts), new)
    finally:
        shutil.rmtree(base, ignore_errors=True)


main()
