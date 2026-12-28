"""UPD-148, 151, 153, 154 and 155 on Windows, in the real window: files dropped again, lines that are there already, fins with two sides,
mesh normals, the way back from Checks and options, the two examples, and round parts that are stood up. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-142' / 'on_windows.py'
text = pattern.read_text(encoding='utf-8').split("\n\ndef eyes(")[0]
for old, new in (("scale=None, limit=700):", "scale=None, limit=700, extra={}):"), ("    began = time.monotonic()\n", "    env.update({'AT_MOST': str(limit), **extra})\n    began = time.monotonic()\n")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, str(pattern), 'exec'))
REVIEWS = HERE.parent


def on_the_rocket(name, *parts, **options):
    """The scripts that take a checkout, an empty folder and the files of the rocket."""
    return script(name, tree, tempfile.mkdtemp(), files, *parts, **options)


def alone(name, *parts, **options):
    """The scripts that take a checkout only."""
    return script(name, tree, *parts, **options)


def pictures(name):
    (shots / name).mkdir(parents=True, exist_ok=True)
    return dict(PICTURES=str(shots / name))


def standing(*parts, **options):
    return script('../UPD-155/stand_up.py', tree, tempfile.mkdtemp(), *parts, **options)


def po_solver(*parts, **options):
    folders = tree, tree / 'tools/GHOST', REVIEWS / 'UPD-024_to_028', REVIEWS / 'UPD-013_014', CHECKS, CHECKS / 'moved'
    return script('../UPD-154/po_example.py', *parts, extra=dict(pictures('po'), TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)), AT_MOST='900'), limit=900, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: on_the_rocket('drop_again.py', 'each', 'pair', 'numbered', 'shared', 'saved', 'stale', 'refused'),
         lambda: on_the_rocket('drop_again.py', 'random=40', seed='51'),
         lambda: on_the_rocket('../UPD-151/same_line.py', 'window', 'pair', 'sides', 'image', 'random=100', seed='52'),
         lambda: on_the_rocket('../UPD-153/two_sides.py', 'fins'),
         lambda: on_the_rocket('../UPD-153/two_sides.py', 'given', 'root'),
         lambda: on_the_rocket('../UPD-153/two_sides.py', 'wall', 'cracks', 'together'),
         lambda: alone('../UPD-153/sheet_surface.py', 'nearest=1500', 'cracks', 'open', 'root', 'rounded', 'time', seed='53'),
         lambda: alone('../UPD-154/normals.py', 'same=100', 'arrows=20', 'large', 'time', seed='54'),
         lambda: on_the_rocket('../UPD-154/in_window.py', 'example', 'back', 'random=120', 'shadow', 'opened', seed='55', extra=pictures('window')),
         lambda: on_the_rocket('../UPD-154/in_window.py', 'normals', 'modes', 'refused', start='Windows Classic', seed='56', scale='1.25', extra=pictures('normals')),
         lambda: on_the_rocket('../UPD-154/in_window.py', 'vehicle=16', seed='57'),
         lambda: po_solver('example', 'normals'),
         lambda: standing('sweeps', 'solver', 'moved', 'names', 'pair', 'script'),
         lambda: standing('page', 'everywhere', 'upright', 'after', 'slanted', 'advice', 'dropped', 'commands', 'random=40', seed='58'),
         lambda: standing('looks', extra=pictures('stand')),
         lambda: standing('looks', scale='1.5', extra=pictures('stand large')),
         lambda: on_the_rocket('../UPD-144/mirror_axis.py', shots / 'mirror', 'random=40', 'headless', 'older', seed='59'),
         lambda: on_the_rocket('../UPD-123/drop.py'),
         lambda: on_the_rocket('../UPD-123/drop_names.py')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
for path in [shots / 'stand' / f'{name}.png' for name in ('dialog_Dark_1600', 'page_Windows_Classic_1600')] + sorted((shots / 'normals').glob('*.png'))[:3] + sorted((shots / 'po').glob('*.png'))[:2]:
    if not path.exists():
        print('no picture', path.name)
        continue
    print('===', path.name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
