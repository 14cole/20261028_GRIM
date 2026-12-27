"""UPD-139 on Windows: the colors of the Assembly and PO Solver tabs in every theme, in the real window. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0], str(pattern), 'exec'))
HERE = Path(__file__).resolve().parent
files, shots = work / 'rocket', work / 'shots'


def script(name, *more, start='Dark', limit=600):
    """A script with its own arguments, in a folder of its own."""
    folder = Path(tempfile.mkdtemp())
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', START=start, WORK=str(folder),
               QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
               PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    began = time.monotonic()
    done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / name), *map(str, more)], cwd=folder, env=env,
                          timeout=limit, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    lines = [line for line in done.stdout.splitlines() if line.strip() and not any(word in line for word in noise)]
    return name, done.returncode, time.monotonic() - began, lines


def show(name, ended, seconds, lines):
    right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
    counts[0] += right
    counts[1] += wrong
    print(f'=== {name}: {right} right, {wrong} wrong ({seconds:.0f} s, ended with {ended})')
    print('\n'.join(line[:260] for line in lines[-190:]), flush=True)


show(*script('../UPD-123/rocket_files.py', tree, files))
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: script(*call[0], **call[1]), (
            (('theme_colors.py', tree, work / 'dark', files, shots / 'dark'), {}),
            (('theme_colors.py', tree, work / 'classic', files, shots / 'classic'), dict(start='Windows Classic')),
            (('../warning_colors/faint_warnings.py', shots, 'po', 'assembly', 'combine'), {}))):
        show(*result)
for name in 'classic/Windows Classic', 'classic/Combine datasets Windows Classic', 'dark/Dark', 'PO Solver Windows Classic', 'PO Solver Dark':
    picture(shots / f'{name}.png')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
