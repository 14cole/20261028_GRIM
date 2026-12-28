"""The corrections of FREDDY after the check on the owner's PC, in the real window on Windows: its CSV files as Excel reads them, the picture
of the layers, the status bar, and what must stay as it is. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))
count_and_show = show


def show(name, ended, seconds, lines):              # in these scripts a right line begins with "ok"
    count_and_show(name, ended, seconds, [f'right{line[5:]}' if line.startswith('ok   ') else line for line in lines])


def freddy(name, which, *parts, **options):
    extra = dict(PICTURES=pictures(name), MANY='8', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    return script(which, tree, tempfile.mkdtemp(), files, *parts, extra=extra, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
calls = [lambda: freddy('tables', '../PC_b00f9b82/freddy_tables.py'),
         lambda: freddy('labels', '../PC_b00f9b82/layer_labels.py'),
         lambda: freddy('labels 150', '../PC_b00f9b82/layer_labels.py', scale='1.5'),
         lambda: freddy('window', '../UPD-178/in_window.py', 'layers', 'export', 'tilt', 'handoff', 'state', 'advanced', 'toolbar', 'guide', 'close'),
         lambda: freddy('looks', '../UPD-178/in_window.py', 'looks'),
         lambda: freddy('looks 125', '../UPD-178/in_window.py', 'looks', scale='1.25')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
wanted = [shots / 'labels/labels.png', shots / 'labels 150/labels.png']
for theme in 'Dark', 'Windows_Classic':
    wanted += [shots / 'looks' / f'{theme}_1366_Inverse_Design_a.png', shots / 'looks' / f'{theme}_1366_IBC_Batch_a.png']
for path in wanted:
    print('===', path.parent.name, path.name)
    renamed = path.with_name(f'{path.parent.name.replace(" ", "_")}_{path.name}')
    if path.is_file():
        path.replace(renamed)
    picture(renamed)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
