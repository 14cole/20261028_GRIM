"""UPD-138, 140 and 141 on Windows: views without a result, texts, held curves, and random use, in the real window. on_windows.py CHECKOUT"""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0].replace(
    'HERE = Path(__file__).resolve().parent', f'HERE = Path({str(Path(__file__).resolve().parent)!r})', 1), str(pattern), 'exec'))


def script(name, *more, seed='1', limit=600):
    """One script in a window of its own. The first argument of each is a folder for pictures."""
    folder = Path(tempfile.mkdtemp())
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', SEED=seed, WORK=str(folder),
               QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST'))))
    began, out = time.monotonic(), work / f'{Path(name).stem} {" ".join(more)}'.replace('=', ' ').replace(':', ' ')
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', str(HERE / name), str(out), *more], cwd=folder, env=env,
                              timeout=limit, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        text, ended = done.stdout, done.returncode
    except subprocess.TimeoutExpired as late:
        text, ended = (late.stdout or b'').decode('utf-8', 'replace') if isinstance(late.stdout, bytes) else late.stdout or '', 'nothing, it was stopped'
    return f'{name} {" ".join(more)}, seed {seed}', ended, time.monotonic() - began, out, [
        line for line in text.splitlines() if line.strip() and not any(word in line for word in noise)]


calls = [
    (('cleared_plot.py', 'views', 'others'), {}), (('cleared_plot.py', 'limits', 'sweep', 'tools'), {}),
    (('cleared_plot.py', 'random=200'), dict(seed='21')), (('cleared_plot.py', 'random=200'), dict(seed='22')),
    (('../UPD-140/empty_residual.py', 'says'), {}), (('../UPD-140/empty_residual.py', 'held=150', 'looks'), dict(seed='23')),
    (('../UPD-137/nothing_common.py', 'pairs', 'selected', 'hold', 'unusable'), {}),
    (('../UPD-135/kept_choices.py', 'options', 'update', 'hold', 'random=100'), {}),
    (('../UPD-141/iq_without_data.py', 'says=frequency:overlay'), {}), (('../UPD-141/iq_without_data.py', 'says=azimuth:difference'), {}),
    (('../UPD-141/iq_without_data.py', 'selected', 'random=120'), dict(seed='24')),
    (('../warning_colors/faint_warnings.py', 'plotting'), {})]
folders = {}
with ThreadPoolExecutor(3) as together:
    for name, ended, seconds, out, lines in together.map(lambda call: script(*call[0], **call[1]), calls):
        right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
        counts[0] += right
        counts[1] += wrong
        folders[name.split(',')[0]] = out
        print(f'=== {name}: {right} right, {wrong} wrong ({seconds:.0f} s, ended with {ended})')
        shown = [line for line in lines if not line.startswith('right')][-60:] if right > 60 else lines
        print('\n'.join(line[:300] for line in shown), flush=True)
looks = folders['../UPD-140/empty_residual.py held=150 looks']
for name in 'Windows Classic, nothing', 'Windows Classic, with Hold', 'Dark, nothing', 'Dark, with Hold':
    picture(looks / f'{name}.png')
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
