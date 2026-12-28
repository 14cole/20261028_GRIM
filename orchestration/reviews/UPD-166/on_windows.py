"""UPD-164 to 169 on Windows, in the real window: GHOST's Geometry and Solver pages, and the Assembly tab with its Display menu and the check box for bare metal. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-160' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))


def ghost(name, *parts, **options):
    """pages.py, with pictures in a folder of this name."""
    return script('../UPD-166/pages.py', *parts, extra=dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)), PICTURES=pictures(name)), **options)


def menu(name, *parts, **options):
    """display_menu.py, with the files of the rocket."""
    return script('../UPD-168/display_menu.py', tree, tempfile.mkdtemp(), files, *parts, extra=dict(PICTURES=pictures(name)), **options)


def bare_metal(name, *parts, **options):
    """bare_metal.py, with the files of the rocket and vehicles that were saved with every setting."""
    return script('../UPD-169/bare_metal.py', tree, tempfile.mkdtemp(), files, *parts, extra=dict(PICTURES=pictures(name), KEPT=str(kept)), **options)


kept = work / 'kept'
show(*script('../UPD-123/rocket_files.py', tree, files))
show(*script('../UPD-169/bare_metal.py', 'save', tree, kept))
calls = [lambda: ghost('few', 'curves=0', 'curves=1', 'curves=2'),
         lambda: ghost('twelve', 'curves=3', 'curves=5', 'curves=6'),
         lambda: ghost('many', 'curves=4', 'curves=9'),
         lambda: ghost('incidences', 'curves=7', 'curves=8', 'curves=10'),
         lambda: ghost('round', 'curves=11', 'curves=12', 'half'),
         lambda: ghost('many 125', 'curves=9', scale='1.25'),
         lambda: ghost('many 150', 'curves=9', 'curves=8', scale='1.5', start='Windows Classic'),
         lambda: ghost('live', 'bistatic', 'live'),
         lambda: ghost('kept', 'remembered', 'broken', 'drops'),
         lambda: ghost('plotting', 'plotting', 'more', 'follow'),
         lambda: ghost('random 1', 'random=80', seed='71'),
         lambda: ghost('random 2', 'random=80', seed='72', start='Windows Classic'),
         lambda: ghost('random 3', 'random=60', seed='73', scale='1.25'),
         lambda: script('../UPD-166/mixed_drop.py', extra=dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)))),
         lambda: menu('menu', 'entries', 'hand', 'camera'),
         lambda: menu('themes', 'themes', 'units', 'skin', 'results'),
         lambda: menu('body', 'body', 'drag', 'arrows'),
         lambda: menu('low', 'low', 'hand', scale='1.25'),
         lambda: menu('low 150', 'low', 'themes', scale='1.5', start='Windows Classic'),
         lambda: menu('random 1', 'random=100', seed='74'),
         lambda: menu('random 2', 'random=100', seed='75', start='Windows Classic'),
         lambda: bare_metal('line page', 'page', 'box', 'two'),
         lambda: bare_metal('saved', 'saved'),
         lambda: bare_metal('line page 150', 'low', 'page', scale='1.5', start='Windows Classic'),
         lambda: assembly('less text', 'page', 'rows', 'lead', 'again'),
         lambda: assembly('less text, random', 'random=120', seed='76'),
         lambda: read_again('kept', 'during', 'random=60', seed='77'),
         lambda: script('../UPD-154/in_window.py', tree, tempfile.mkdtemp(), files, 'example', 'back', 'normals', 'shadow', 'random=80', seed='78'),
         lambda: script('../UPD-148/drop_again.py', tree, tempfile.mkdtemp(), files),
         lambda: script('../UPD-142/eyes.py', tree, tempfile.mkdtemp(), files, 'each', 'random=60', 'build', 'zoom', seed='79')]
for call in (lambda: bare_metal('typed', 'typed', 'locked', 'away', 'told'), lambda: bare_metal('line, random', 'random=120', seed='80')):
    show(*call())                   # alone: a number that is typed needs GRIM in front, and only one window can be there
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
wanted = sorted((shots / 'many').glob('one_incidence*'))[:4] + sorted((shots / 'many 150').glob('one_incidence*'))[:2] + sorted((shots / 'menu').glob('*.png'))[:4] + sorted((shots / 'low 150').glob('*.png'))[:4] + sorted((shots / 'line page').glob('*Classic.png')) + sorted((shots / 'line page 150').glob('5_low_1024.png'))
for path in wanted:
    print('===', path.parent.name, path.name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
