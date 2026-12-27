"""UPD-143, 144, 146 and 147 on Windows, in the real window: parts mirrored across x, y or z, the names of sides, the list of single
placements, the eyes, and the check marks in GRIM's lists. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-142' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\n\ndef eyes(")[0], str(pattern), 'exec'))


def on_the_rocket(name, folder, *parts, **options):
    return script(name, tree, work / folder, files, shots / folder, *parts, **options)


def marks():
    """The check marks: a script that needs the checkout on the path only."""
    return script('../UPD-146/check_marks.py', shots / 'marks')


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: on_the_rocket('mirror_axis.py', 'looks', 'looks'),
         lambda: on_the_rocket('mirror_axis.py', 'looks large', 'looks', start='Windows Classic', scale='1.5'),
         lambda: on_the_rocket('mirror_axis.py', 'mirror 1', 'random=60', seed='41'),
         lambda: on_the_rocket('mirror_axis.py', 'mirror 2', 'random=60', seed='42', start='Windows Classic', scale='1.25'),
         lambda: on_the_rocket('mirror_axis.py', 'fields', 'turned', 'headless', 'older'),
         lambda: on_the_rocket('../UPD-146/sides.py', 'sides', 'camera', 'sectors', 'words', 'texts'),
         lambda: on_the_rocket('../UPD-147/plain_names.py', 'names'),
         lambda: on_the_rocket('../UPD-142/eyes.py', 'eyes', 'random=60', 'each', seed='43'),
         marks]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
for path in [shots / 'names' / f'usual names {theme} 1250.png' for theme in ('Dark', 'Windows Classic')] + sorted((shots / 'looks large').glob('window *.png'))[:1] + [
        shots / 'marks' / f'{name}.png' for name in ('PPT, datasets, Windows Classic', 'PPT, datasets, Dark', 'FREDDY, Selection, Windows Classic', 'Assembly, parts, Windows Classic')]:
    if not path.exists():
        print('no picture', path.name)
        continue
    print('===', path.name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
