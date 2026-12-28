"""Does GRIM start on Windows when the small file that pywin32 keeps in the temporary folder is damaged? damaged_cache.py CHECKOUT

pywin32 writes gen_py/VERSION/dicts.dat when it is first used. It is empty for a moment while another program writes it, and stays so when that
program is ended just then. Three programs that were started together met that once."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree, started, wrong = Path(sys.argv[1]).resolve(), time.monotonic(), 0
env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join((str(tree), str(tree / 'tools/GHOST'))), QT_QPA_PLATFORM='offscreen')
START = "import GRIM_Backend.ui.app\nfrom GRIM_Backend.reports import report\nprint('GRIM starts; pywin32 is there:', report.win32com is not None, end='; ')\n" \
        "print('it reaches another program:', report.win32com is not None and bool(report.win32com.client.Dispatch('Scripting.FileSystemObject').GetTempName()))"


def start(name):
    global wrong
    done = subprocess.run([sys.executable, '-W', 'ignore', '-c', START], cwd=tempfile.mkdtemp(), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=200)
    right = done.returncode == 0 and 'program: True' in done.stdout
    wrong += not right
    print('right' if right else 'WRONG', f'{name}: {done.stdout.strip()!r}', '\n'.join(done.stderr.strip().splitlines()[-3:]), flush=True)


where = subprocess.run([sys.executable, '-c', 'import win32com; print(win32com.__gen_path__)'], capture_output=True, text=True, env=env).stdout.strip()
print('pywin32 keeps its files in', where.replace(str(Path.home()), 'HOME'))
start('as it is')
file = Path(where) / 'dicts.dat'
print('the file is there:', file.exists(), file.stat().st_size if file.exists() else '')
kept = file.read_bytes() if file.exists() else None
file.parent.mkdir(parents=True, exist_ok=True)
for name, content in (('an empty file', b''), ('half of a file', (kept or b'\x80\x04\x95')[:5]), ('something else in the file', b'garbage\n' * 20)):
    file.write_bytes(content)
    start(name)
    print('       afterward the file has', file.stat().st_size if file.exists() else 'gone', 'bytes')
file.unlink(missing_ok=True) if kept is None else file.write_bytes(kept)
start('as it was')
for path in list(Path(where).glob('dicts.dat')):
    path.unlink()
together = [subprocess.Popen([sys.executable, '-W', 'ignore', '-c', START], cwd=tempfile.mkdtemp(), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(6)]
ended = [one.communicate(timeout=300) + (one.returncode,) for one in together]
print(f'six started together without that file: {sum(code == 0 for _out, _err, code in ended)} start; {sorted({err.strip().splitlines()[-1] for _out, err, code in ended if code})}')
print(f'ALL IN {time.monotonic() - started:.0f} s: {5 - wrong} right, {wrong} wrong', flush=True)
