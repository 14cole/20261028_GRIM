"""UPD-129 on Windows: directions of every kind of body against exact fields, and the real window. on_windows.py CHECKOUT"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0], str(pattern), 'exec'))


def script(name, *more, limit=900):
    """These scripts take the checkout first, then a folder for their files."""
    out = work / f'{Path(name).stem}'
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1',
               QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen',
               PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    began = time.monotonic()
    done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / name), str(tree), str(out), *map(str, more)], cwd=tempfile.mkdtemp(), env=env,
                          timeout=limit, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    return name, done.returncode, time.monotonic() - began, [
        line for line in done.stdout.splitlines() if line.strip() and not any(word in line for word in noise)]


HERE = Path(__file__).resolve().parent
shots = work / 'shots'
with ThreadPoolExecutor(2) as together:
    for name, ended, seconds, lines in together.map(lambda call: script(*call), (
            ('body_axes.py',), ('window_route.py', shots), ('round_body.py',), ('colors.py', shots), ('several_steps.py',))):
        right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
        counts[0] += right
        counts[1] += wrong
        print(f'=== {name}: {right} right, {wrong} wrong ({seconds:.0f} s, ended with {ended})')
        print('\n'.join(line[:420] for line in lines[-120:]), flush=True)
for name in 'sentri', 'says nothing', 'another body', 'colors Windows Classic', 'colors Dark':
    picture(shots / f'{name}.png')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
