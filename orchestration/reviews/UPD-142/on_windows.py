"""UPD-142 on Windows: the eyes of Assembly's parts list, on a rocket with every kind of part, in the real window. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0], str(pattern), 'exec'))
HERE = Path(__file__).resolve().parent
files, shots = work / 'rocket', work / 'shots'


def script(name, *more, start='Dark', seed='1', scale=None, limit=700):
    """A script with its own arguments, in a folder of its own."""
    folder = Path(tempfile.mkdtemp())
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', START=start, SEED=seed, WORK=str(folder),
               QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', **({'QT_SCALE_FACTOR': scale} if scale else {}),
               PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    began = time.monotonic()
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / name), *map(str, more)], cwd=folder, env=env,
                              timeout=limit, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = done.stdout, done.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    lines = [line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]
    return f'{name} {" ".join(map(str, more[4:]))}, starts in {start}, seed {seed}, {scale or 1} times the size', ended, time.monotonic() - began, lines


def show(name, ended, seconds, lines):
    right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
    counts[0] += right
    counts[1] += wrong
    print(f'=== {name}: {right} right, {wrong} wrong ({seconds:.0f} s, ended with {ended})')
    print('\n'.join([*(line[:900] for line in lines[:-80] if line.startswith(('WRONG', 'PROBLEM', '      step'))), *(line[:900 if line.startswith('WRONG') else 300] for line in lines[-80:])]), flush=True)


def eyes(folder, *parts, **options):
    return script('eyes.py', tree, work / folder, files, shots / folder, *parts, **options)


show(*script('../UPD-123/rocket_files.py', tree, files))
with ThreadPoolExecutor(3) as together:
    for result in together.map(lambda call: eyes(*call[0], **call[1]), (
            (('each', 'each', 'build'), {}), (('classic', 'colors', 'zoom', 'rings'), dict(start='Windows Classic')), (('large', 'each', 'colors'), dict(scale='1.5')),
            (('random 1', 'random=110'), dict(seed='31')), (('random 2', 'random=110'), dict(seed='32', start='Windows Classic', scale='1.25')))):
        show(*result)
for name in 'classic/Windows Classic', 'classic/Dark', 'large/Windows Classic', 'each/body hidden':
    picture(shots / f'{name}.png')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
