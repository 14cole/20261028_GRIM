"""UPD-156 on Windows: the compiled ray search, the processes, and long runs in the PO Solver tab. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-142' / 'on_windows.py'
text = pattern.read_text(encoding='utf-8').split("\n\ndef eyes(")[0]
for old, new in (("scale=None, limit=700):", "scale=None, limit=700, extra={}):"), ("    began = time.monotonic()\n", "    env.update({'AT_MOST': str(limit), **extra})\n    began = time.monotonic()\n")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, str(pattern), 'exec'))
REVIEWS = HERE.parent
folders = tree, tree / 'tools/GHOST', REVIEWS / 'UPD-024_to_028', REVIEWS / 'UPD-013_014', CHECKS, CHECKS / 'moved'


def plain(name, *parts):
    """Without a window; the arguments are shown from the first one on."""
    return script(f'../UPD-156/{name}', *parts)


def in_window(*parts):
    return script('../UPD-156/in_window.py', *parts, extra=dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders))))


def in_turn(*calls):
    """One after the other, as each takes all processors."""
    for name, call in calls:
        print(f'--- {name}', flush=True)
        show(*call())


in_turn(('every triangle', lambda: plain('every_triangle.py', '4')), ('every triangle, other bodies', lambda: plain('every_triangle.py', '5')),
        ('processes', lambda: plain('processes.py', 'same', 'late', 'unstarted')), ('killed', lambda: plain('processes.py', 'killed=8', 'error')),
        ('canceled', lambda: plain('processes.py', 'canceled=12', 'together', 'scripts')),
        ('in the window, solve', lambda: in_window('solve', 'ghost')), ('in the window, cancel', lambda: in_window('cancel', 'replace')),
        ('in the window, others', lambda: in_window('waiting', 'others')), ('in the window, closed', lambda: in_window('closed')),
        ('in the window, times', lambda: in_window('times')))
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
