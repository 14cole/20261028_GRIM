"""UPD-149, 150 and 152 on Windows: with Hold, the slider replaces only its own curves, in the real window. on_windows.py CHECKOUT"""
from pathlib import Path

other = Path(__file__).resolve().parents[1] / 'UPD-145' / 'on_windows.py'
before, after = other.read_text(encoding='utf-8').split("\ncalls = [")
exec(compile(before, str(other), 'exec'))
held = lambda *parts, **options: (('held_slider.py', *parts), dict(limit=1100, **options))
calls = [
    held('each=plots', 'bands'), held('each=polarization'), held('each=phase:0,1'), held('each=phase:2,3,4'), held('each=phase:5,6,7'),
    held('random=150', seed='61'), held('random=150', seed='62'), held('random=150', seed='63'),
    (('../UPD-145/sweeps.py', 'play'), {}), (('../UPD-145/sweeps.py', 'busy=60'), dict(seed='64', limit=1100)),
    (('../UPD-138/cleared_plot.py', 'sweep', 'random=100'), dict(seed='65')),
    (('../UPD-131/held_colors.py', 'colors', 'linked', 'markers'), dict(limit=1100))]
exec(compile('with ThreadPoolExecutor' + after.split('\nwith ThreadPoolExecutor', 1)[1], str(other), 'exec'))
