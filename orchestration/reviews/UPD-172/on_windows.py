"""UPD-171, 172 and 175 on Windows, in the real window: Results over all frequencies and Save table, the 3-D view with many points and the title,
and files that go missing and are there again. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))


def cuts(name, *parts, **options):
    """all_cuts.py: the Results page against files that are built without each part."""
    return script('../UPD-171/all_cuts.py', tree, tempfile.mkdtemp(), files, *parts, extra=dict(PICTURES=pictures(name)), **options)


def view(name, *parts, **options):
    """clean_view.py: dots, message and title."""
    return script('../UPD-172/clean_view.py', tree, tempfile.mkdtemp(), files, *parts, extra=dict(PICTURES=pictures(name)), **options)


def back(*parts, **options):
    """back_again.py: files that are gone and there again."""
    return script('../UPD-175/back_again.py', tree, tempfile.mkdtemp(), files, *parts, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: cuts('numbers', 'numbers', seed='91'),
         lambda: cuts('sample', 'sample', 'saved', 'beside', seed='92'),
         lambda: cuts('busy', 'busy', 'random=80', seed='93'),
         lambda: cuts('numbers 150', 'numbers', seed='94', scale='1.5', start='Windows Classic'),
         lambda: view('view', 'dots', 'message', 'names', 'pick'),
         lambda: view('title 125', 'title', 'pick', scale='1.25'),
         lambda: view('title 150', 'title', 'message', scale='1.5', start='Windows Classic'),
         lambda: view('random 1', 'random=80', seed='95'),
         lambda: view('random 2', 'random=60', seed='96', scale='1.25', start='Windows Classic'),
         lambda: back('each', 'opened'),
         lambda: back('around', 'changed', 'often', 'private'),
         lambda: back('random=80', seed='97'),
         lambda: back('random=80', seed='98'),
         lambda: script('../UPD-170/held_files.py', tree, tempfile.mkdtemp(), files, 'each', 'private', 'random=60', seed='99'),
         lambda: script('../UPD-142/eyes.py', tree, tempfile.mkdtemp(), files, 'each', 'random=60', 'build', 'zoom', seed='100'),
         lambda: read_again('kept', 'solved', 'during', 'idle', 'half', 'locked', 'random=40', seed='101'),
         lambda: assembly('less text', 'page', 'rows', 'lead', 'again', 'random=60', seed='102')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
wanted = [shots / 'view' / 'dots_300.png', shots / 'view' / 'message floating.png', shots / 'title 150' / 'title Windows Classic.png']
wanted += [shots / 'numbers' / 'results_all.png', shots / 'numbers' / 'results_change.png', shots / 'numbers 150' / 'results_all.png']
for path in wanted:
    if not path.exists():
        print('no picture', path.name)
        continue
    print('===', path.parent.name, path.name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
