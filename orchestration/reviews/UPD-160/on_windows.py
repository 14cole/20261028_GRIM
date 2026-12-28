"""UPD-160 to 163 on Windows, in the real window: the Assembly tab with less text, the PO Solver tab with its list of runs beside the shape. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-142' / 'on_windows.py'
text = pattern.read_text(encoding='utf-8').split("\n\ndef eyes(")[0]
for old, new in (("scale=None, limit=700):", "scale=None, limit=600, extra={}):"), ("    began = time.monotonic()\n", "    env.update({'AT_MOST': str(limit), **extra})\n    began = time.monotonic()\n")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, str(pattern), 'exec'))
REVIEWS = HERE.parent
folders = tree, tree / 'tools/GHOST', REVIEWS / 'UPD-024_to_028', REVIEWS / 'UPD-013_014', CHECKS, CHECKS / 'moved'


def pictures(name):
    (shots / name).mkdir(parents=True, exist_ok=True)
    return str(shots / name)


def assembly(name, *parts, **options):
    """less_text.py with the files of the rocket, and pictures in a folder of this name."""
    return script('../UPD-160/less_text.py', tree, tempfile.mkdtemp(), files, *parts, extra=dict(PICTURES=pictures(name)), **options)


def read_again(*parts, **options):
    return script('../UPD-160/read_again.py', tree, tempfile.mkdtemp(), files, *parts, **options)


def po_solver(name, *parts, folder='po', **options):
    return script(f'../{name}', *parts, extra=dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)), PICTURES=pictures(folder)), **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: assembly('page', 'page', 'rows', 'lead'),
         lambda: assembly('again', 'again', 'mesh', 'said'),
         lambda: assembly('many', 'many=3000', 'low'),
         lambda: assembly('low 125', 'low', scale='1.25'),
         lambda: assembly('low 150', 'low', 'rows', scale='1.5', start='Windows Classic'),
         lambda: assembly('random 1', 'random=120', seed='61'),
         lambda: assembly('random 2', 'random=120', seed='62', start='Windows Classic'),
         lambda: po_solver('UPD-162/runs_apart.py', 'twins', 'skins', 'looks', 'long', seed='63'),
         lambda: po_solver('UPD-162/runs_apart.py', 'columns', 'many', seed='64'),
         lambda: po_solver('UPD-162/runs_apart.py', 'columns', 'many', seed='65', scale='1.5'),
         lambda: po_solver('UPD-163/clicks.py', 'each', 'drag', 'box', 'going', seed='66'),
         lambda: po_solver('UPD-163/clicks.py', 'random=120', seed='67'),
         lambda: po_solver('UPD-162/rocket_runs.py', folder='rocket runs'),
         lambda: po_solver('UPD-073/tab_window.py', 'sizes', pictures('sizes')),
         lambda: po_solver('UPD-073/tab_window.py', 'sizes', pictures('sizes 125'), scale='1.25'),
         lambda: po_solver('UPD-073/tab_window.py', 'sizes', pictures('sizes 150'), scale='1.5'),
         lambda: po_solver('UPD-078/another_mesh.py'),
         lambda: po_solver('UPD-156/in_window.py', 'solve', 'cancel'),
         lambda: po_solver('UPD-156/in_window.py', 'replace', 'waiting', 'others'),
         lambda: read_again('kept', 'solved', 'during', 'idle', 'half', 'locked'),
         lambda: read_again('random=60', seed='68')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*po_solver('UPD-073/tab_window.py', 'answers'))                    # alone, as it measures times
wanted = [shots / 'page' / name for name in ('2_checked.png', '5_Windows_Classic.png')] + sorted((shots / 'low 150').glob('*.png'))[:1]
for path in wanted + [shots / 'rocket runs' / f'{name}.png' for name in ('five_1280', 'five_1366', 'going', 'theme_Windows')]:
    if not path.exists():
        print('no picture', path.name)
        continue
    print('===', path.parent.name, path.name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
