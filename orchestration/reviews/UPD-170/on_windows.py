"""UPD-170 on Windows, in the real window, with files that are really held by another handle. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))


def held(*parts, **options):
    """held_files.py, with the files of the rocket."""
    return script('../UPD-170/held_files.py', tree, tempfile.mkdtemp(), files, *parts, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: held('each', 'view'),
         lambda: held('adding', 'asking'),
         lambda: held('returns', 'unused'),
         lambda: held('around', 'saved'),
         lambda: held('result', 'private'),
         lambda: held('random=80', seed='85'),
         lambda: held('random=80', seed='86'),
         lambda: read_again('kept', 'solved', 'during', 'idle', 'half', 'locked', 'random=40', seed='87')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
