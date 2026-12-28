"""UPD-183 and 184 on Windows, in the real window: material files dragged out of Explorer with the mouse, random drags as the system passes them on, and the zoom of the plot. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-182' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\ncalls = [")[0].replace("Path(__file__)", f"Path({str(pattern)!r})"), str(pattern), 'exec'))


def explorer(name, *parts, own=''):
    """The mouse of this machine: nothing else may stand over the window meanwhile."""
    return script('../../checks/explorer_drag.py', tree, tempfile.mkdtemp(), *parts,
                  extra=dict(PICTURES=pictures(name), OWN=own, AT_MOST='400', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST')))))


show(*explorer('explorer', 'po', 'assembly', 'datasets'))
show(*explorer('another program', 'po', 'assembly', own='1'))
drops, zoom = '../UPD-183/drops.py', '../UPD-184/zoom.py'
calls = [lambda: window(drops, 'drags', 'random', 'turned', seed='7'),
         lambda: window(drops, 'drags 125', 'random', 'other', scale='1.25', start='Windows Classic', seed='8'),
         lambda: window(drops, 'drags 150', 'random', 'all', scale='1.5', seed='9'),
         lambda: window(drops, 'lines', 'all', 'folders', 'kinds', 'solve', seed='10'),
         lambda: window(drops, 'looks', 'looks'),
         lambda: window(drops, 'looks 125', 'looks', scale='1.25'),
         lambda: window(zoom, 'zoom', 'random', 'clicks', 'numbers', 'plotting', seed='7'),
         lambda: window(zoom, 'zoom 125', 'random', 'clicks', scale='1.25', start='Windows Classic', seed='8'),
         lambda: window(zoom, 'zoom 150', 'random', 'numbers', scale='1.5', start='Neutral Dark', seed='9')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*script('../../checks/random_use.py', tree, tempfile.mkdtemp(), 6670, 200, 'PO Solver'))
for folder, names in (('explorer', ('explorer', 'after_po', 'explorer_assembly', 'after_assembly')), ('another program', ('explorer',)), ('drags', ('rocket', 'rocket_0_nose')), ('drags 125', ('rocket',)), ('zoom', ('zoom_20', 'zoom_60')),
                      ('zoom 125', ('zoom_60',)), ('zoom 150', ('zoom_60',))):
    for name in names:
        path = shots / folder / f'{name}.png'
        if path.is_file():
            print('===', folder, name)
            picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
