"""UPD-149, 150 and 152 on Windows: only the random part of held_slider.py, with realistic waiting times. on_windows_random.py CHECKOUT"""
from pathlib import Path

other = Path(__file__).resolve().parents[1] / 'UPD-145' / 'on_windows.py'
before, after = other.read_text(encoding='utf-8').split("\ncalls = [")
exec(compile(before, str(other), 'exec'))
calls = [(('held_slider.py', 'random=150'), dict(limit=1100, seed=str(seed))) for seed in (61, 62, 63, 66, 67, 68)]
exec(compile('with ThreadPoolExecutor' + after.split('\nwith ThreadPoolExecutor', 1)[1], str(other), 'exec'))
