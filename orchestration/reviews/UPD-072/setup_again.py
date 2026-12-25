"""Does GRIM start after Setup was run again over an installation that is already there?

    setup_again.py CHECKOUT [OLD_REQUIREMENTS]        (default: requirements.txt at the root of this repository, which is the one of `main`)

Copies the checkout into an empty folder and makes a real environment there: first with the old requirements, then with those of the checkout over
them. On Windows Setup_GRIM.bat itself does both. After each one, GRIM's main window is opened with all its tabs.
Needs about 1.5 GB for a while.
"""
import os, pathlib, platform, shutil, subprocess, sys, tempfile, time

tree = pathlib.Path(sys.argv[1]).resolve()
old = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parents[3] / 'requirements.txt').resolve()
windows, good = sys.platform == 'win32', True
OPEN = r"""
import os, sys, tempfile
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path[:0] = [os.getcwd()]
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
app = QApplication([])
import matplotlib, numpy, scipy, PySide6
from GRIM_Backend.ui.app import GrimCutWindow
window = GrimCutWindow(settings=QSettings(os.path.join(tempfile.mkdtemp(), 'grim.ini'), QSettings.IniFormat))
window.show(); app.processEvents()
names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
for i in range(len(names)):
    window.main_tabs.setCurrentIndex(i); app.processEvents()
before = sys.getrefcount(None)
for _ in range(1000):
    window.main_tabs.setTabText(0, names[0])
lost = before - sys.getrefcount(None)
try:
    import h5py
    hdf = h5py.__version__
except ImportError:
    hdf = 'missing'
print('GRIM opens:', ' | '.join(names), '- PySide6', PySide6.__version__, '- h5py', hdf, '- numpy', numpy.__version__, '- 1000 calls lose', lost, 'references to None', flush=True)
os._exit(0)
"""


def run(command, folder, **more):
    return subprocess.run([str(c) for c in command], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', **more)


base = pathlib.Path(tempfile.mkdtemp(prefix='grim_setup_'))
print(platform.platform(), 'Python', platform.python_version(), flush=True)
try:
    folder = base / 'GRIM'
    shutil.copytree(tree, folder, ignore=shutil.ignore_patterns('.git', '.venv', '__pycache__'))
    new = (folder / 'requirements.txt').read_bytes()
    made = run([sys.executable, '-m', 'venv', folder / '.venv'], base)
    assert not made.returncode, made.stdout
    python = folder / '.venv' / ('Scripts/python.exe' if windows else 'bin/python')
    for name, wanted in (('before', old.read_bytes()), ('after', new)):
        (folder / 'requirements.txt').write_bytes(wanted)
        began = time.time()
        if windows:
            done = run(['cmd', '/c', 'Setup_GRIM.bat'], folder, input='\n\n')
            fine = done.returncode == 0 and 'Setup complete' in done.stdout
        else:
            done = run([python, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', 'requirements.txt'], folder)
            fine = done.returncode == 0
        spoken = [line.strip() for line in done.stdout.splitlines() if line.startswith(('ERROR', 'WARNING')) or 'Error' in line or 'requires' in line or 'incompatible' in line]
        opened = run([python, '-W', 'ignore', '-c', OPEN], folder)
        said = next((line for line in opened.stdout.splitlines() if line.startswith('GRIM opens')), None)
        good &= bool(fine and said)
        print(f"{'right' if fine and said else 'WRONG'} {name}: {'Setup complete' if fine else 'SETUP FAILED'} in {time.time() - began:.0f} s; {said or 'GRIM DOES NOT OPEN: ' + ' '.join(opened.stdout.split())[-400:]}", flush=True)
        for line in spoken[:8]:
            print('         it says:', line[:220], flush=True)
finally:
    shutil.rmtree(base, ignore_errors=True)
print('ALL RIGHT' if good else 'WRONG')
sys.exit(not good)
