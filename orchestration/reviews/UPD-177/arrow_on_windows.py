"""UPD-177 on Windows: does the arrow at the end of the plot tools always open its menu in GHOST's own window? First alone, then beside other windows. arrow_on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parent / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split('\ncalls = [')[0].replace('Path(__file__)', f'Path({str(pattern)!r})'), str(pattern), 'exec'))


def own(name, **options):
    front = options.pop('front', None)
    more = dict(FRONT='1') if front else {}
    return script('../UPD-177/narrow_window.py', 'own', 'own', extra=dict(TREE=str(tree), PYTHONPATH=os.pathsep.join(map(str, folders)), PICTURES=pictures(name), **more), **options)


print('--- alone', flush=True)
for call in (lambda: own('alone'), lambda: own('alone, in front', front=True), lambda: own('alone 150', scale='1.5'), lambda: own('alone 150, in front', scale='1.5', front=True)):
    show(*call())
print('--- beside other windows', flush=True)
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), [lambda: own('beside 1'), lambda: narrow('random 1', 'random=60', seed='141'), lambda: narrow('random 2', 'random=60', seed='142'), lambda: own('beside 2', front=True), lambda: own('beside 3', scale='1.5')]):
        show(*result)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
