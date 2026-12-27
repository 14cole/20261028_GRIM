"""Titles beside y labels in low windows, the words of the legends, and the kept choices (UPD-136) on Windows: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(Path(__file__).resolve().parent)!r})', 1), str(pattern), 'exec'))

out = run('../UPD-134/title_label.py', 'medium', 'long', limit=900)
for name in 'medium 1280 x 720, four curves', 'long 1100 x 700, four curves':
    picture(out / f'{name}.png')
out = run('../UPD-134/residual_names.py', 'curves', 'others', 'again', 'names', limit=900)
picture(out / 'looks and datasets B.png')
run('../UPD-135/kept_choices.py', 'options', 'update', 'hold', 'random=150', limit=700)
run('../UPD-135/kept_choices.py', 'options', scale='1.5', limit=300)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
