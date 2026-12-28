"""The Windows starters (.bat): do their import checks pass, and does each one open its window?

    python starters.py CHECKOUT

Everywhere: runs the Python lines that stand in Launch_GRIM.bat, Setup_GRIM.bat, Launch_FREDDY_GUI.bat and
Launch_GHOST_GUI.bat, in the starter's own folder. A starter that fails there never opens its window.
On Windows it also starts each one for real, from a .venv in CHECKOUT that sees the installed packages, waits for the
window and closes the program again. It makes and removes .venv only if CHECKOUT has none.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
windows = os.name == 'nt'
right = wrong = 0
started = time.monotonic()


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    print(f'{"ok   " if good else "WRONG"} {text}', flush=True)


def last(text):
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[-1][:300] if lines else ''


clean = {name: value for name, value in os.environ.items() if name not in ('PYTHONPATH', 'VIRTUAL_ENV', 'QT_QPA_PLATFORM', 'MPLBACKEND')}
quiet = dict(clean, QT_QPA_PLATFORM='offscreen') if not windows else clean
STARTERS = ('Setup_GRIM.bat', 'Launch_GRIM.bat', 'tools/FREDDY/Launch_FREDDY_GUI.bat', 'tools/GHOST/Launch_GHOST_GUI.bat')

for name in STARTERS:
    path = tree / name
    text = path.read_text(encoding='utf-8', errors='replace')
    codes = list(dict.fromkeys(re.findall(r'-c "([^"]+)"', text)))
    commands = [('-c', code if windows else code.replace(',pythoncom', '')) for code in codes]
    script = re.search(r'set "(\w+)=%~dp0([^"]+\.py)"', text)
    if script and re.search(rf'"%{script[1]}%" --check', text):
        commands.append((str(path.parent / script[2].replace('\\', os.sep)), '--check'))
    for command in commands:
        done = subprocess.run([sys.executable, *command], cwd=path.parent, env=quiet, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        say(done.returncode == 0, f'{name}: {" ".join(command)[:110]}' + ('' if done.returncode == 0 else f' -> {last(done.stderr)}'))

if windows:
    import ctypes
    from ctypes import wintypes

    import psutil
    user = ctypes.windll.user32

    def shown(processes):
        """Visible top-level windows of these processes: title and size."""
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def look(handle, _):
            owner = wintypes.DWORD()
            user.GetWindowThreadProcessId(handle, ctypes.byref(owner))
            if owner.value in processes and user.IsWindowVisible(handle):
                title = ctypes.create_unicode_buffer(300)
                user.GetWindowTextW(handle, title, 300)
                area = wintypes.RECT()
                user.GetWindowRect(handle, ctypes.byref(area))
                if title.value and area.right - area.left > 200:
                    found.append((title.value, area.right - area.left, area.bottom - area.top))
            return True

        user.EnumWindows(look, 0)
        return found

    def programs():
        """Python processes that run a file of this checkout."""
        mine = {}
        for process in psutil.process_iter(['pid', 'name', 'cmdline']):
            line = ' '.join(process.info['cmdline'] or ())
            if 'python' in (process.info['name'] or '').lower() and str(tree).lower() in line.lower() and process.pid != os.getpid() and 'starters.py' not in line:
                mine[process.pid] = process
        return mine

    own = tree / '.venv'
    made = not own.exists()
    if made:
        subprocess.run([sys.executable, '-m', 'venv', '--system-site-packages', '--without-pip', str(own)], check=True)
    try:
        for name in STARTERS[1:]:
            begun = time.monotonic()
            # The program inherits what the starter writes to: a pipe would stay open until its window is closed.
            with tempfile.TemporaryFile() as output:
                done = subprocess.run(['cmd.exe', '/d', '/c', str(tree / name.replace('/', '\\'))], stdin=subprocess.DEVNULL, env=clean, stdout=output, stderr=subprocess.STDOUT, timeout=200)
                output.seek(0)
                told = output.read().decode('utf-8', 'replace')
            titles = []
            while done.returncode == 0 and not titles and time.monotonic() - begun < 120:
                time.sleep(.5)
                titles = shown(programs())
            time.sleep(3)
            still = programs()
            say(titles and still, f'{name}: ' + (f'window {titles[0]} after {time.monotonic() - begun - 3:.0f} s' if titles else f'no window, exit code {done.returncode}: {last(told)}'))
            if not titles:
                print('      ' + '\n      '.join(told.splitlines()[-25:]), flush=True)
            for process in still.values():
                for each in [*process.children(recursive=True), process]:
                    try:
                        each.kill()
                    except psutil.Error:
                        pass
            time.sleep(2)
    finally:
        if made:
            shutil.rmtree(own, ignore_errors=True)
print(f'=== {right} right, {wrong} wrong, {time.monotonic() - started:.0f} s, starters of {tree.name}', flush=True)
sys.exit(1 if wrong else 0)
