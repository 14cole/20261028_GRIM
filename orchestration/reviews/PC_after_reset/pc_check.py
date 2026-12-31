r"""What a real PC shows of the present `main` that GitHub's machines can't: long runs on all of its processors, GRIM after an
update over an older folder, and the pages on its own screen.

    GRIM_FOLDER\.venv\Scripts\python.exe pc_check.py GRIM_FOLDER [facts] [pages] [po] [full_wave] [ghost]

It opens GRIM's windows by itself, at first several at a time, with files and settings in a temporary folder that it removes
again. It doesn't use the mouse pointer, PowerPoint or the network, and it changes no setting of Windows, none of GRIM's saved
settings and no file of GRIM. Pictures, tables and the full texts go to the folder "results" beside it. About seven minutes.
"""
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEWS, CHECKS = HERE.parent, HERE.parents[1] / 'checks'
tree, results = Path(sys.argv[1]).resolve(), HERE / 'results'
wanted = sys.argv[2:] or ['facts', 'pages', 'po', 'full_wave', 'ghost']
windows, started = os.name == 'nt', time.monotonic()
counts = [0, 0]
NOISE = ('propagateSizeHints', 'findfont', 'plugin does not support', 'QFont::', 'setPointSize', 'constrained_layout', 'super().draw()')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # a pipe on Windows has no letter for a minus sign
shutil.rmtree(results, ignore_errors=True)                  # of an earlier run of this script
(results / 'texts').mkdir(parents=True)
work = Path(tempfile.mkdtemp(prefix='grim-pc-check-'))


def script(name, path, *arguments, limit=300, **extra):
    """One of the review scripts in a folder of its own. Its full text goes to results/texts, and a summary is printed."""
    folder, pictures = work / name, results / 'pictures' / name
    folder.mkdir()
    pictures.mkdir(parents=True)
    paths = CHECKS, tree, tree / 'tools/GHOST', REVIEWS / 'UPD-024_to_028', REVIEWS / 'UPD-013_014', CHECKS / 'moved'
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, paths)), PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
                       QT_QPA_PLATFORM='windows' if windows else 'offscreen', TEMP=str(folder), TMP=str(folder), TMPDIR=str(folder), WORK=str(folder),
                       TREE=str(tree), PICTURES=str(pictures), START='Dark', SEED=os.environ.get('SEED', '1'), AT_MOST=str(limit), **extra)
    began = time.monotonic()
    with open(results / 'texts' / f'{name}.txt', 'w+', encoding='utf-8', errors='replace') as text:
        try:
            ended = subprocess.run([sys.executable, '-W', 'ignore', str(REVIEWS / path), *(str(each).replace('OUT', str(folder / 'out')) for each in arguments)],
                                   cwd=folder, env=environment, stdin=subprocess.DEVNULL, stdout=text, stderr=subprocess.STDOUT, timeout=limit + 60).returncode
        except subprocess.TimeoutExpired:
            ended = 'nothing, it was stopped'
        text.seek(0)
        lines = [line.rstrip() for line in text if line.strip() and not any(word in line for word in NOISE)]
    tables = results / 'tables'
    for each in folder.rglob('*.csv'):
        if each.name in ('one.csv', 'cases_uncertainty.csv', 'tilt_TE.csv') or each.parent.name == 'tables':
            tables.mkdir(exist_ok=True)
            shutil.copy(each, tables / f'{name} {each.name}')
    return name, ended, time.monotonic() - began, lines


def tracebacks(lines):
    """Each traceback in the text: its last line, the functions it names, and whether it only names files of Python itself. The part "ghost" ends
    processes of a run by force, and Python then may print that the pipe to them is gone."""
    for number, line in enumerate(lines):
        if line.lstrip().startswith('Traceback'):
            end = next((at for at in range(number + 1, len(lines)) if not lines[at].startswith((' ', '\t'))), len(lines) - 1)
            block = '\n'.join(lines[number:end + 1])
            files = re.findall(r'File "([^"]+)", line (\d+), in (\S+)', block)
            own = bool(files) and all('multiprocessing' in file.lower() or 'threading.py' in file.lower() or file == '<string>' for file, _, _ in files)
            yield own, f'{lines[end]} (' + ', '.join(f'{re.split(chr(92) * 2 + "|/", file)[-1]}:{at} {function}' for file, at, function in files[-4:]) + ')'


def show(name, ended, seconds, lines, keep=()):
    good, bad = sum(line.startswith(('right', 'ok ')) for line in lines), [line for line in lines if line.startswith(('WRONG', 'PROBLEM'))]
    found = list(tracebacks(lines))
    bad += ['WRONG ' + text for own, text in found if not (own and name == 'ghost')]
    if ended != 0 or not good and name not in ('files', 'colors'):
        bad.append(f'WRONG {name} ended with {ended}: ' + ' | '.join(lines[-3:])[-600:])
    counts[0] += good
    counts[1] += len(bad)
    print(f'--- {name}: {good} right, {len(bad)} wrong, {seconds:.0f} s')
    notes = ["no fault, Python's own message after a process was ended by force: " + text for own, text in found if own and name == 'ghost']
    for line in [*bad, *notes, *(line for line in lines if line not in bad and any(re.search(each, line) for each in keep))]:
        print('   ', line[:420])
    sys.stdout.flush()


def saved_settings():
    """A mark of GRIM's saved settings, to see that they stay as they are. Their content isn't shown."""
    mark = hashlib.sha256()
    if windows:
        import winreg

        def read(key, path):
            with winreg.OpenKey(key, path) as opened:
                keys, values, _ = winreg.QueryInfoKey(opened)
                for number in range(values):
                    mark.update(repr(winreg.EnumValue(opened, number)).encode())
                for below in sorted(winreg.EnumKey(opened, number) for number in range(keys)):
                    mark.update(below.encode())
                    read(opened, below)
        for name in ('GRIM', 'GHOST', 'CEM Tools'):
            try:
                read(winreg.HKEY_CURRENT_USER, rf'Software\{name}')
            except FileNotFoundError:
                mark.update(b'none')
    return mark.hexdigest()


def program_files():
    """GRIM's own files with their sizes and times."""
    return {str(each.relative_to(tree)): (each.stat().st_size, each.stat().st_mtime_ns)
            for part in ('GRIM_Backend', 'tools') for each in (tree / part).rglob('*') if each.is_file() and each.suffix != '.pyc'}


def programs():
    """Python programs that work with this checkout or with this script's folder."""
    import psutil
    found = {}
    for process in psutil.process_iter(['name', 'cmdline']):
        line = ' '.join(process.info['cmdline'] or ()).lower()
        if 'python' in (process.info['name'] or '').lower() and process.pid != os.getpid() and (str(work).lower() in line or str(REVIEWS).lower() in line):
            found[process.pid] = line[:160]
    return found


SCREEN = """
from PySide6.QtWidgets import QApplication
app = QApplication([])
print(', '.join(f'{s.size().width()} x {s.size().height()} at {round(100 * s.devicePixelRatio())} percent' for s in app.screens()),
      '| Windows colors:', app.styleHints().colorScheme().name.lower(), '| style', app.style().objectName())
"""


def facts():
    import psutil
    print(f'{platform.system()} {platform.release()} {platform.version()}, Python {platform.python_version()}, {psutil.cpu_count(logical=False)} cores and {psutil.cpu_count()} threads, '
          f'{psutil.virtual_memory().total / 2 ** 30:.0f} GB, {psutil.virtual_memory().available / 2 ** 30:.0f} GB free')
    shown = subprocess.run([sys.executable, '-c', SCREEN], capture_output=True, text=True, timeout=60, env=dict(os.environ, **({} if windows else {'QT_QPA_PLATFORM': 'offscreen'})))
    print('screens:', shown.stdout.strip() or shown.stderr.strip()[-300:])
    if windows:
        import winreg
        for name in ('PowerPoint.Application', 'Excel.Application'):
            try:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, name + r'\CurVer') as key:
                    print(f'{name}: {winreg.QueryValueEx(key, "")[0]}')
            except OSError:
                print(f'{name}: not installed')
    sys.stdout.flush()


def pages():
    """The tabs side by side, as nothing here is timed: every tab in every theme, ISAR and Mask Cut, FREDDY, and the tables of Assembly."""
    files, shots = results / 'files', results / 'pictures'
    show(*script('files', 'UPD-123/rocket_files.py', tree, files))
    everything = results / 'pictures' / 'all tabs'
    everything.mkdir(parents=True)
    calls = [(('colors', 'PC_27f42d0b/native_colors.py', tree, 'OUT', 'inner', 'none', everything), ['blocks', 'bright on the dark', 'dark on the light', 'color scheme']),
             (('isar', 'UPD-180/in_window.py', tree, 'OUT', files, 'images', 'cut', 'scene', 'noise', 'cancel'), ['401 by 401']),
             (('freddy', 'UPD-178/in_window.py', tree, 'OUT', files, 'layers', 'export', 'tilt', 'handoff', 'state', 'advanced', 'guide', 'close', 'looks'), []),
             (('assembly', 'UPD-171/all_cuts.py', tree, 'OUT', files, 'saved'), [])]
    with ThreadPoolExecutor(min(3, max(1, (os.cpu_count() or 2) // 2))) as together:
        for result, (_, keep) in zip(together.map(lambda call: script(*call[0]), calls), calls):
            show(*result, keep=keep)
    print('    expected above: the white slide on the PPT tab (936 x 610), and dark blue rows and buttons on the Windows Classic theme (#000080)')
    # what there is to look at, on three sheets
    from PIL import Image
    looks = sorted((shots / 'freddy').glob('*1366*_a.png')) or sorted((shots / 'freddy').glob('*.png'))
    for name, found in (('1 all tabs, Dark', sorted(everything.glob('Dark *.png'))), ('2 all tabs, Windows Classic', sorted(everything.glob('Windows Classic *.png'))),
                        ('3 ISAR and FREDDY', [*sorted((shots / 'isar').glob('*.png'))[:4], *looks[:5]])):
        if not found:
            continue
        wide, high, across = 1000, 640, 3 if len(found) > 6 else 2
        sheet = Image.new('RGB', (across * wide, -(-len(found) // across) * high), 'magenta')
        for number, path in enumerate(found):
            picture = Image.open(path).convert('RGB')
            picture.thumbnail((wide - 8, high - 8))
            sheet.paste(picture, (number % across * wide + 4, number // across * high + 4))
        sheet.save(results / f'sheet {name}.jpg', quality=85)
        print(f'    sheet {name}.jpg: {len(found)} pictures')
    sys.stdout.flush()


def po():
    """Long runs in processes: the example rocket at 10 GHz with 360 azimuths, with processes and with threads alone, canceled, and GRIM closed in a run."""
    show(*script('po', 'UPD-156/in_window.py', 'solve', 'cancel', 'closed', limit=420), keep=['the rocket', '^--- '])


def full_wave():
    """The example rocket in "Full wave", bare and coated: its levels, its time and memory against what the tab tells, and a run that is canceled."""
    show(*script('full_wave', 'UPD-275/on_pc.py', tree, limit=600), keep=['took', 'canceled after'])


def ghost():
    """A sweep of frequencies in processes: canceled at random moments, repeated, and GRIM closed during it."""
    show(*script('ghost', 'UPD-174/in_window.py', 'cancel=6', 'whole', 'close'), keep=['s with up to', 'runs canceled', '^--- '])


settings, files_before = saved_settings(), program_files()
try:
    for part in wanted:
        globals()[part]()
    time.sleep(2)
    left = programs()
    for good, text in ((not left, f'programs left behind: {left or "none"}'), (saved_settings() == settings, "GRIM's saved settings are as before"),
                       (program_files() == files_before, "GRIM's own files are as before")):
        counts[not good] += 1
        print('right' if good else 'WRONG', text)
finally:
    for _ in range(20):                                     # Windows lets go of files a moment later
        shutil.rmtree(work, ignore_errors=True)
        if not work.exists():
            break
        time.sleep(.5)
if work.exists():
    print('still there, please delete:', work)
if os.environ.get('GITHUB_ACTIONS') == 'true':
    import base64
    for path in sorted(results.glob('sheet*.jpg')):
        text = base64.b64encode(path.read_bytes()).decode()
        print('PICTURE', path.name.replace(' ', '_').replace(',', ''))
        print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong. Pictures, tables and full texts: {results}', flush=True)
