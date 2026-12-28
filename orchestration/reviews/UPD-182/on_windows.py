"""UPD-182 on Windows, in the real window: Mask Cut on Composite with the mouse, random cuts against the exact field, and ISAR as before. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))
count_and_show = show


def show(name, ended, seconds, lines):              # in these scripts a right line begins with "ok"
    count_and_show(name, ended, seconds, [f'right{line[5:]}' if line.startswith('ok   ') else line for line in lines])


def window(which, name, *parts, **options):
    """A script in the window, with pictures in a folder of this name."""
    extra = dict(PICTURES=pictures(name), AT_MOST='500', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    if options.get('start'):
        extra['START'] = options['start']
    given = (files,) if which.startswith('../UPD-180') else ()
    return script(which, tree, tempfile.mkdtemp(), *given, *parts, extra=extra, **options)


calls = [lambda: window('../UPD-182/in_window.py', 'axes', 'axes'),
         lambda: window('../UPD-182/in_window.py', 'classic 125', 'axes', scale='1.25', start='Windows Classic'),
         lambda: window('../UPD-182/in_window.py', 'scale 150', 'axes', 'panels', scale='1.5'),
         lambda: window('../UPD-182/in_window.py', 'panels', 'panels', 'slider', 'other'),
         lambda: window('../UPD-182/in_window.py', 'beyond', 'beyond', seed='7'),
         lambda: window('../UPD-182/in_window.py', 'beyond 125', 'beyond', scale='1.25', start='Windows Classic', seed='8'),
         lambda: script('../UPD-182/notes.py', tree, 120, 11),
         lambda: script('../UPD-182/composite_cuts.py', tree, 4, 10, extra=dict(LOOK='1')),
         lambda: script('../UPD-182/composite_cuts.py', tree, 6, 11),
         lambda: script('../UPD-180/cuts.py', tree, 6, 11),
         lambda: window('../UPD-180/in_window.py', 'isar', 'cut', 'scene', 'noise', 'cancel')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*window('../UPD-182/in_window.py', 'circle', 'circle'))       # alone: it takes 2 GB and all processors
show(*script('../../checks/random_use.py', tree, tempfile.mkdtemp(), 6671, 200, 'Plotting'))
for folder, names in (('axes', ('composite_mask_drawn', 'composite_comparison_set')), ('scale 150', ('composite_mask_drawn', 'composite_panels')), ('beyond', ('beyond_beyond',)), ('beyond 125', ('beyond_beyond',)), ('circle', ('circle_720',))):
    for name in names:
        path = shots / folder / f'{name}.png'
        if path.is_file():
            print('===', folder, name)
            picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
