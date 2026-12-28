"""UPD-156 on Windows: a process of a PO run is ended at bad moments, one part after the other. on_windows_killed.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parent / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\n\nin_turn((")[0], str(pattern), 'exec'))
in_turn(('often', lambda: plain('killed_again.py', 'often')), ('asking', lambda: plain('killed_again.py', 'asking')),
        ('starting', lambda: plain('killed_again.py', 'starting')), ('started', lambda: plain('killed_again.py', 'started')), ('at random', lambda: plain('killed_again.py', 'random=50')),
        ('the real calculation', lambda: plain('processes.py', 'killed=12')))
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
