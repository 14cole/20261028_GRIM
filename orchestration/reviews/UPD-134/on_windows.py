"""The names and colors of held curves in Phase residual A − B (UPD-134) on Windows, and the other phase views again: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(Path(__file__).resolve().parent)!r})', 1), str(pattern), 'exec'))

out = run('residual_names.py', limit=900)
for name in '10 curves', 'looks and datasets B', 'names long, A and B unlike', 'crowded two datasets B 1100 10':
    picture(out / f'{name}.png')
run('residual_names.py', 'curves', 'others', 'crowded', scale='1.5', limit=700)
run('../UPD-131/held_colors.py', 'which', 'colors', 'linked', 'markers', limit=700)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
