"""The legend and the colors of held curves in Magnitude + phase, and the panels linked to an I/Q view (UPD-131 to 133) on Windows: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(Path(__file__).resolve().parent)!r})', 1), str(pattern), 'exec'))

out = run('held_colors.py', 'which', 'colors', 'linked', 'markers', 'crowded', limit=900)
for name in 'three datasets Magnitude + phase', 'three datasets Frequency phase-slope fit', '10 looks Frequency phase-slope fit':
    picture(out / f'{name}.png')
run('held_colors.py', 'colors', 'linked', 'crowded', scale='1.5', limit=700)
run('../UPD-130/panel_legends.py', 'truth', 'use', 'exports', limit=700)
run('../UPD-130/panel_legends.py', 'sizes', 'names', limit=700)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
