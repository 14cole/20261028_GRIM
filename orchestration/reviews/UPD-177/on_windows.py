"""UPD-177 on Windows, in the real window: the plot tools of GHOST's Geometry page in narrow windows, at three scales of the display. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))


def narrow(name, *parts, **options):
    """narrow_window.py, with pictures in a folder of this name."""
    return script('../UPD-177/narrow_window.py', *parts, extra=dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)), PICTURES=pictures(name)), **options)


calls = [lambda: narrow('100', 'widths'),
         lambda: narrow('125', 'widths', scale='1.25'),
         lambda: narrow('150', 'widths', scale='1.5'),
         lambda: narrow('tools', 'tools', 'own'),
         lambda: narrow('tools 150', 'tools', 'own', scale='1.5'),
         lambda: narrow('random 1', 'random=80', seed='131'),
         lambda: narrow('random 2', 'random=80', seed='132', start='Windows Classic'),
         lambda: narrow('random 3', 'random=60', seed='133', scale='1.25'),
         lambda: ghost('kept', 'remembered', 'broken', 'drops'),
         lambda: ghost('plotting', 'plotting', 'more', 'follow'),
         lambda: ghost('pages, random', 'random=60', seed='134')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
for path in [shots / folder / f'{name}.png' for folder in ('100', '150') for name in ('Windows_Classic_1024', 'Windows_Classic_1280', 'Dark_1024')]:
    if path.is_file():
        print('===', path.parent.name, path.name)
        picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
