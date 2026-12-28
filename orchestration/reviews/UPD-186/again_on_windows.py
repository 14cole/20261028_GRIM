"""UPD-186 on Windows, in the real window: only the findings of the first version, and the real file windows. again_on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().with_name('on_windows.py')
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))


def file_windows(folder, *parts):
    return given('../UPD-186/file_windows.py', *parts, folder=folder)


show(*script('../UPD-123/rocket_files.py', tree, files))
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), [lambda: vehicle('cases', 'cases'), lambda: vehicle('kept', 'kept'), lambda: vehicle('script', 'script', 'other')]):
        show(*result)
show(*file_windows('hidden', 'hidden'))                 # these need the mouse and the keyboard for themselves
show(*file_windows('shown', 'shown'))
show(*vehicle('click', 'click'))
show(*vehicle('offline', 'offline'))
for path in sorted(shots.glob('hidden/*.png')) + sorted(shots.glob('shown/*.png'))[:2] + sorted(shots.glob('click/*.png')):
    print('===', path.parent.name, path.name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
