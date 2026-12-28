"""UPD-186 on Windows: folders in the parts list, and the copy of a vehicle with all its files. folders_on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().with_name('on_windows.py')
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))


def folders(folder, *parts, **options):
    return given('../UPD-186/folders.py', *parts, folder=folder, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: folders('kept', 'kept', 'stale', 'tab'),
         lambda: folders('marked', 'marked', 'drops'),
         lambda: folders('random 11', 'random=150', seed='11'),
         lambda: folders('random 12', 'random=150', seed='12', start='Windows Classic'),
         lambda: folders('copies', 'copies', 'lost'),
         lambda: folders('names', 'names', seed='2'),
         lambda: folders('names again', 'names', seed='3'),
         lambda: folders('during', 'during'),
         lambda: folders('failures', 'failures'),
         lambda: folders('scripts', 'scripts'),
         lambda: folders('look', 'look'),
         lambda: folders('look 150', 'look', scale='1.5')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*folders('large', 'large'))                        # alone, as it measures times
show(*folders('typed', 'typed'))                        # and these need the mouse and the keyboard
show(*given('../UPD-186/rows_dragged.py', folder='dragged'))
show(*script('../../checks/explorer_drag.py', tree, tempfile.mkdtemp(), 'assembly', 'folders', extra=dict(PICTURES=pictures('explorer'), AT_MOST='400')))
for each in 'hidden', 'shown':
    show(*given('../UPD-186/file_windows.py', each, 'copy', folder=f'copy {each}'))
for name in ('look/theme_Dark', 'look/theme_Windows_Classic', 'look/menu_move_to', 'look/deep_1126', 'look 150/deep_1024', 'dragged/dragging', 'explorer/over_a_folder', 'copy hidden/window_1', 'copy hidden/window_3'):
    path = shots / f'{name}.png'
    print('===', name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
