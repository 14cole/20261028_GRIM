"""UPD-176 on Windows, in the real window: builds after the output name was confirmed or changed back, files that are missing,
damaged or of another kind, and responses that are solved again while GRIM is open. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))


def given(name, *parts, **options):
    """A script that wants the checkout, a folder of its own and the files of the rocket."""
    return script(name, tree, tempfile.mkdtemp(), files, *parts, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: given('../UPD-175/same_name.py'),
         lambda: given('../UPD-176/output_names.py', 'empty', 'random=100', seed='111'),
         lambda: given('../UPD-176/output_names.py', 'random=100', seed='112'),
         lambda: given('../UPD-176/output_names.py', 'random=100', seed='113'),
         lambda: given('../UPD-176/output_names.py', 'random=100', seed='114'),
         lambda: given('../UPD-175/back_again.py', 'each', 'opened', 'private'),
         lambda: given('../UPD-175/back_again.py', 'around', 'changed', 'random=80', seed='115'),
         lambda: given('../UPD-170/held_files.py', 'each', 'returns', 'result', 'random=60', seed='116'),
         lambda: given('../UPD-176/damaged_in_window.py', 'vehicle'),
         lambda: given('../UPD-176/damaged_in_window.py', 'dropped', 'results'),
         lambda: given('../UPD-176/damaged_in_window.py', 'gaps'),
         lambda: given('../UPD-176/damaged_in_window.py', 'dialogs'),
         lambda: given('../UPD-176/other_files.py', 'empty', 'pages'),
         lambda: given('../UPD-176/other_files.py', 'rings', 'windows', 'dropped'),
         lambda: given('../UPD-176/solved_again.py', 'each', 'around'),
         lambda: given('../UPD-176/solved_again.py', 'moments', 'random=100', seed='117'),
         lambda: script('../UPD-176/summary.py', tempfile.mkdtemp(), Path(tree) / 'GRIM_Backend/assembly/example/rocket.grim', Path(files) / 'latch.grim', extra=dict(PYTHONPATH=os.pathsep.join(map(str, folders))))]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
