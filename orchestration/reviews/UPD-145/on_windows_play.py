"""UPD-145 on Windows: the slider, Play, random use while calculations are slow, ISAR images and large cuts, in the real window.
on_windows_play.py CHECKOUT"""
from pathlib import Path

other = Path(__file__).resolve().parent / 'on_windows.py'
before, after = other.read_text(encoding='utf-8').split("\ncalls = [")
exec(compile(before, str(other), 'exec'))
calls = [
    sweeps('play'), sweeps('busy=70', seed='51'), sweeps('busy=70', seed='52'), sweeps('busy=70', seed='53'), sweeps('only_a=frequency'),
    (('isar_sweeps.py',), dict(limit=1100)), (('../UPD-141/long_sweep.py',), {}), (('../UPD-138/cleared_plot.py', 'sweep', 'random=100'), dict(seed='54'))]
exec(compile('with ThreadPoolExecutor' + after.split('\nwith ThreadPoolExecutor', 1)[1], str(other), 'exec'))
