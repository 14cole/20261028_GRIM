"""UPD-186 on Windows, in the real window: the vehicle's file, File with Recent, Find files…, and what earlier updates of the Assembly tab brought. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))


def given(name, *parts, folder=None, **options):
    """A script that wants the checkout, a folder of its own and the files of the rocket; pictures in a folder of this name."""
    extra = dict(PICTURES=pictures(folder)) if folder else {}
    return script(name, tree, tempfile.mkdtemp(), files, *parts, extra=extra, **options)


def vehicle(folder, *parts, **options):
    return given('../UPD-186/vehicle_files.py', *parts, folder=folder, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: vehicle('walk', 'walk', 'rings', 'sources', 'old', 'script'),
         lambda: vehicle('random 4', 'random=100', seed='4'),
         lambda: vehicle('random 5', 'random=100', seed='5'),
         lambda: vehicle('random 6', 'random=100', seed='6', start='Windows Classic'),
         lambda: vehicle('failures', 'failures', 'other', 'view'),
         lambda: vehicle('names', 'names', 'drafts', 'bare'),
         lambda: vehicle('cases', 'cases', 'kept'),
         lambda: vehicle('sizes', 'sizes'),
         lambda: vehicle('sizes 125', 'sizes', scale='1.25'),
         lambda: vehicle('sizes 150', 'sizes', scale='1.5'),
         lambda: vehicle('large', 'large', 'forbidden'),
         lambda: given('../UPD-170/held_files.py', 'each', 'returns', 'result'),
         lambda: given('../UPD-175/back_again.py', 'each', 'opened', 'private'),
         lambda: given('../UPD-176/output_names.py', 'empty', 'random=80', seed='143'),
         lambda: given('../UPD-176/damaged_in_window.py', 'vehicle', 'dropped'),
         lambda: given('../UPD-176/solved_again.py', 'each', 'around')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*vehicle('offline', 'offline'))                    # alone, as it measures times
show(*vehicle('click', 'click'))                        # and these need the mouse and the keyboard
for each in 'hidden', 'shown':
    show(*given('../UPD-186/file_windows.py', each, folder=each))
for name in ('walk/2_built', 'walk/3_recent', 'click/clicked', 'sizes/sizes_Dark_1024', 'sizes 150/sizes_Windows_Classic_1024', 'sizes 125/menu_Windows_Classic', 'names/bare_True', 'names/names_menu'):
    path = shots / f'{name}.png'
    print('===', name)
    picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
