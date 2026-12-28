"""UPD-186 on Windows: only the real file windows, with the real keyboard, and their pictures. file_windows_on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().with_name('on_windows.py')
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))
show(*script('../UPD-123/rocket_files.py', tree, files))
for folder in 'hidden', 'shown':
    show(*given('../UPD-186/file_windows.py', folder, folder=folder))
for path in sorted(shots.glob('*/window_*.png')):
    if path.stem in ('window_1', 'window_2', 'window_6', 'window_7'):
        print('===', path.parent.name, path.name)
        picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
