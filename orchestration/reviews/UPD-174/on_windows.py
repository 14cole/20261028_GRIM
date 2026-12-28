"""UPD-173 and 174 on Windows: the FMM's check of thin sheets, and Stop in a sweep that runs in processes, without and in the real window. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))
window_174 = dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)))


def limits(*parts, **options):
    """limits.py: no window."""
    return script('../UPD-173/limits.py', tree, *parts, **options)


def stops(*parts, **options):
    """stops.py: no window."""
    return script('../UPD-174/stops.py', tree, *parts, **options)


def in_window(*parts, **options):
    """in_window.py: Cancel on GHOST's Solver page."""
    return script('../UPD-174/in_window.py', *parts, extra=window_174, **options)


# These measure times or processes: one after the other.
show(*stops('asked=12', 'flat=12', 'failed', seed='103'))
show(*stops('round=8', 'after=1', seed='104'))
show(*in_window('cancel=8', 'whole', seed='105'))
show(*in_window('lost', 'close', seed='106'))
show(*limits('solve=50,3', 'solve=100'))
calls = [lambda: limits('exact=20', 'nearest=20'),
         lambda: limits('moved'),
         lambda: limits('damage=70', seed='107'),
         lambda: ghost('more', 'more', 'follow'),
         lambda: ghost('random', 'random=60', seed='108')]
with ThreadPoolExecutor(2) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
