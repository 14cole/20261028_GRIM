"""The parts of on_windows.py whose own limits and expectations were wrong in the first run, once more. on_windows_again.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().with_name('on_windows.py')
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))

show(*script('../UPD-123/rocket_files.py', tree, files))
show(*cuts('busy', 'busy', seed='93'))
calls = [lambda: cuts('random', 'random=80', 'beside', 'sample', seed='93'),
         lambda: back('each', 'opened'),
         lambda: back('random=80', seed='98'),
         lambda: back('random=160', seed='109'),
         lambda: view('pick 150', 'pick', 'dots', scale='1.5', seed='110')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
