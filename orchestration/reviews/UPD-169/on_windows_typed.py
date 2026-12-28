"""UPD-169 on Windows: numbers that are typed into the boxes of a line part while another window comes in front. on_windows_typed.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-166' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split('\ncalls = [')[0], str(pattern), 'exec'))
for call in (lambda: bare_metal('typed', 'typed', 'locked', 'away', 'told'), lambda: assembly('less text, random', 'random=120', seed='76'),
             lambda: assembly('less text, random', 'random=120', seed='84'), lambda: assembly('lead', 'lead', 'again', 'said')):
    show(*call())                   # one after another: only one window can be in front
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
