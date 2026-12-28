"""UPD-181 on Windows, in the real window: FREDDY's reports for random stacks against those of the version before, and its one-line texts.
on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-178' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../../checks/starters.py'")[0], str(pattern), 'exec'))


def window_script(name, which, *parts, version=tree, out=None, **options):
    extra = dict(PICTURES=pictures(name), AT_MOST='300', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, version, version / 'tools/GHOST'))))
    return script(which, version, out or tempfile.mkdtemp(), files, *parts, extra=extra, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
folders = {version: work / name for version, name in ((older, 'reports old'), (tree, 'reports new'))}
calls = [lambda: window_script('old', '../UPD-181/reports.py', 1, 4, 5, 8, 9, 11, version=older, out=folders[older]),
         lambda: window_script('new', '../UPD-181/reports.py', 1, 4, 5, 8, 9, 11, out=folders[tree]),
         lambda: window_script('lines', '../UPD-181/lines.py'),
         lambda: window_script('lines 125', '../UPD-181/lines.py', scale='1.25', start='Windows Classic'),
         lambda: window_script('lines 150', '../UPD-181/lines.py', scale='1.5')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*script('../UPD-181/reports.py', 'same', folders[older], folders[tree]))
for name in 'lines', 'lines 125', 'lines 150':
    path = shots / name / 'status bars.png'
    renamed = path.with_name(f'{name.replace(" ", "_")}.png')
    if path.is_file():
        path.replace(renamed)
        print('===', name)
        picture(renamed)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
