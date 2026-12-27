"""The legends beside the panels of Phase Analysis and Polarization (UPD-130) on Windows: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0], str(pattern), 'exec'))

out = run('panel_legends.py', 'truth', 'use', limit=700)
names = run('panel_legends.py', 'names', limit=400)
for view in 'Magnitude + phase', 'Channel strengths - ratios', 'Channel phase difference':
    picture(names / f'names long, unlike {view} 3.png')
run('panel_legends.py', 'exports', 'seconds', limit=400)
run('panel_legends.py', 'sizes', limit=400)
run('panel_legends.py', 'names', scale='1.5', limit=400)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
