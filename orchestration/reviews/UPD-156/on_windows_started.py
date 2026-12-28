"""UPD-156 on Windows: a process of a PO run ends when another one has just started. on_windows_started.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parent / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\n\nin_turn((")[0], str(pattern), 'exec'))
in_turn(('started', lambda: plain('killed_again.py', 'started')), ('asking', lambda: plain('killed_again.py', 'asking')), ('started again', lambda: plain('killed_again.py', 'started')))
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
