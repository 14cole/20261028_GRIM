"""UPD-186 on Windows with the vehicles on a network drive that has a letter: a share of this machine itself. on_a_drive.py CHECKOUT

Path.resolve() gives a file on such a drive another name (\\\\server\\share\\... in place of X:\\...). With the scripts for folders, the copy, the
vehicle's file and results from before a change.
"""
from pathlib import Path

pattern = Path(__file__).resolve().with_name('on_windows.py')
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))
import subprocess

LETTER = 'X:'
ROOT, SERVER = 'X:\\', '\\\\localhost\\grimtest\\'
shared = Path(tempfile.mkdtemp()).resolve()
for command in (['net', 'share', f'grimtest={shared}', '/grant:everyone,full'], ['net', 'use', LETTER, r'\\localhost\grimtest', '/persistent:no']):
    answer = subprocess.run(command, capture_output=True, text=True, errors='replace')
    print(command[1], answer.returncode, ' '.join((answer.stdout + answer.stderr).split())[:200], flush=True)
if not Path(ROOT).exists():
    answer = subprocess.run(['subst', LETTER, str(shared)], capture_output=True, text=True, errors='replace')
    print('a drive with a letter for a folder of this machine in its place:', answer.returncode, (answer.stdout + answer.stderr).strip()[:200])
(Path(ROOT) / 'a file.txt').write_text('x', encoding='utf-8')
print('a file there is', (Path(ROOT) / 'a file.txt').resolve(), flush=True)
SERVER = SERVER if Path(SERVER).exists() else ROOT


def on_drive(name, script_, *parts, root=ROOT, **options):
    """A script with its vehicles on the drive, in a folder of this name."""
    options.setdefault('limit', 900)
    return script(script_, tree, tempfile.mkdtemp(), files, *parts, extra=dict(PLACE=f'{root}{name}', PICTURES=pictures(name), AT_MOST='600'), **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
folder_, vehicle_, old_ = '../UPD-186/folders.py', '../UPD-186/vehicle_files.py', '../UPD-186/old_results.py'
calls = [lambda: on_drive('old results', old_, 'each'),
         lambda: on_drive('kept', folder_, 'kept', 'stale', 'tab'),
         lambda: on_drive('copies', folder_, 'copies', 'lost', 'names'),
         lambda: on_drive('failures', folder_, 'failures', 'scripts'),
         lambda: on_drive('random', folder_, 'random=120', seed='13'),
         lambda: on_drive('walk', vehicle_, 'walk', 'rings', 'sources', 'cases', 'kept'),
         lambda: on_drive('names', vehicle_, 'names', 'drafts', 'other'),
         lambda: on_drive('vehicles', vehicle_, 'random=100', seed='13'),
         lambda: on_drive('copies on the server', folder_, 'copies', 'stale', root=SERVER),
         lambda: on_drive('vehicles on the server', vehicle_, 'walk', 'cases', 'random=60', seed='14', root=SERVER)]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*script(old_, tree, tempfile.mkdtemp(), files, 'typed', 'other', extra=dict(AT_MOST='600')))     # needs the keyboard: alone, and on this machine's own drive
subprocess.run(['net', 'use', LETTER, '/delete', '/y'], capture_output=True)
subprocess.run(['net', 'share', 'grimtest', '/delete', '/y'], capture_output=True)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
