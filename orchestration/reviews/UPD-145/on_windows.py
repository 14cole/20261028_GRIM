"""UPD-145 on Windows: exported sweeps, the slider and Play for every kind of plot, in the real window. on_windows.py CHECKOUT"""
from pathlib import Path

pattern_145 = Path(__file__).resolve().parents[1] / 'UPD-138' / 'on_windows.py'
exec(compile(pattern_145.read_text(encoding='utf-8').split("\n\ncalls = [")[0], str(pattern_145), 'exec'))
HERE = Path(__file__).resolve().parent
sweeps = lambda *parts, **options: (('sweeps.py', *parts), dict(limit=1100, **options))
calls = [
    sweeps('each=plots:azimuth_rect,azimuth_polar'), sweeps('each=plots:frequency,elevation_sweep'), sweeps('each=plots:waterfall,sector_stats'),
    sweeps('each=plots:compare,delta_map'), sweeps('each=phase:0,1'), sweeps('each=phase:2,3'), sweeps('each=phase:4,5'), sweeps('each=phase:6,7'),
    sweeps('each=polarization'), sweeps('each=measure'), sweeps('missing=plots'), sweeps('missing=phase'), sweeps('play'),
    sweeps('busy=60', seed='51'), sweeps('busy=60', seed='52'), sweeps('only_a=frequency'),
    (('isar_sweeps.py',), dict(limit=1100)), (('../UPD-141/long_sweep.py',), {}), (('../UPD-138/cleared_plot.py', 'sweep', 'random=100'), dict(seed='53'))]
with ThreadPoolExecutor(3) as together:
    for name, ended, seconds, out, lines in together.map(lambda call: script(*call[0], **call[1]), calls):
        right, wrong = (sum(line.startswith(word) for line in lines) for word in ('right', 'WRONG'))
        counts[0] += right
        counts[1] += wrong
        print(f'=== {name}: {right} right, {wrong} wrong ({seconds:.0f} s, ended with {ended})')
        shown = [line for line in lines if not line.startswith('right')][-60:] if right > 60 else lines[-60:]
        print('\n'.join(line[:300] for line in shown), flush=True)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
