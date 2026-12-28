"""UPD-178 on Windows, in the real window: FREDDY's pages, its files, projects of the version before, and every starter. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nkept = work / 'kept'")[0], str(pattern), 'exec'))
count_and_show = show


def show(name, ended, seconds, lines):              # in these scripts a right line begins with "ok"
    count_and_show(name, ended, seconds, [f'right{line[5:]}' if line.startswith('ok   ') else line for line in lines])


older = tree.parent / 'before'
if not older.exists():                              # main, as the board records it: its projects have to open
    subprocess.run([sys.executable, str(CHECKS / 'checkout.py'), str(older), 'main'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def freddy(name, *parts, version=tree, kept=None, many=8, **options):
    """in_window.py, with pictures in a folder of this name."""
    extra = dict(PICTURES=pictures(name), MANY=str(many), PYTHONPATH=os.pathsep.join(map(str, (CHECKS, version, version / 'tools/GHOST'))), **({'KEPT': str(kept)} if kept else {}))
    return script('../UPD-178/in_window.py', version, tempfile.mkdtemp(), files, *parts, extra=extra, **options)


show(*script('../../checks/starters.py', tree))
show(*script('../UPD-178/mixes.py', tree, 20, 7))
for seed in '1', '2':
    show(*freddy(f'save {seed}', 'save', version=older, kept=work / f'kept {seed}', seed=seed))
calls = [lambda: freddy('layers', 'layers', 'export'),
         lambda: freddy('tilt', 'tilt', 'handoff', 'state'),
         lambda: freddy('pages', 'advanced', 'toolbar', 'guide', 'close'),
         lambda: freddy('open 1', 'open', kept=work / 'kept 1', seed='1'),
         lambda: freddy('open 2', 'open', kept=work / 'kept 2', seed='2', start='Windows Classic'),
         lambda: freddy('looks 125', 'looks', 'toolbar', scale='1.25'),
         lambda: freddy('looks 150', 'looks', 'layers', scale='1.5'),
         lambda: freddy('looks', 'looks')]
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: call(), calls):
        show(*result)
show(*script('../../checks/random_use.py', tree, tempfile.mkdtemp(), 6662, 200, 'FREDDY'))
for name in ('Windows_Classic_1366_Impedance_a', 'Dark_1366_Off_Angle_a', 'Windows_Classic_1366_Thickness_a', 'Dark_1366_Material_Mix_a', 'Windows_Classic_1366_Inverse_Design_a'):
    for folder in ('looks', 'looks 150'):
        path = shots / folder / f'{name}.png'
        if path.is_file():
            print('===', folder, name)
            picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
