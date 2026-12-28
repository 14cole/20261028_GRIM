"""UPD-179 and UPD-180 on Windows, in the real window: levels, cuts, Mask Cut with the mouse, pictures. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))
count_and_show = show


def show(name, ended, seconds, lines):              # in these scripts a right line begins with "ok"
    count_and_show(name, ended, seconds, [f'right{line[5:]}' if line.startswith('ok   ') else line for line in lines])


def window(name, *parts, **options):
    """in_window.py, with pictures in a folder of this name."""
    extra = dict(PICTURES=pictures(name), AT_MOST='500', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    if options.get('start'):
        extra['START'] = options['start']
    return script('../UPD-180/in_window.py', tree, tempfile.mkdtemp(), files, *parts, extra=extra, **options)


calls = [lambda: script('../UPD-180/cuts.py', tree, 16, 6),
         lambda: script('../UPD-179/levels.py', tree, 16, 5),
         lambda: window('dark'),
         lambda: window('classic', start='Windows Classic'),
         lambda: window('scale 125', 'images', 'cut', 'scene', scale='1.25'),
         lambda: window('scale 150', 'images', 'cut', 'scene', scale='1.5')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*script('../../checks/random_use.py', tree, tempfile.mkdtemp(), 6661, 200, 'Plotting'))
for folder, names in (('dark', ('image_at_the_start', 'scene_include')), ('classic', ('composite_Recommended', 'mask_drawn')), ('scale 150', ('image_at_the_start', 'mask_drawn'))):
    for name in names:
        path = shots / folder / f'{name}.png'
        if path.is_file():
            print('===', folder, name)
            picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
