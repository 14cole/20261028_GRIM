"""The Legend button in the views of Phase Analysis and Polarization (UPD-128) on Windows: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0], str(pattern), 'exec'))

out = run('legend_button.py', limit=1200)
for name in 'phase_analysis Magnitude + phase', 'phase_analysis Frequency phase-slope fit', 'polarization Channel strengths - ratios', 'slide phase_analysis Magnitude + phase on', 'slide phase_analysis Magnitude + phase off':
    picture(out / f'{name}.png')
run('legend_button.py', 'views', scale='1.5', limit=600)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
