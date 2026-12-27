"""The choices that the analysis pages keep (UPD-135) on Windows, and held curves of Phase residual A − B again: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(Path(__file__).resolve().parent)!r})', 1), str(pattern), 'exec'))

out = run('kept_choices.py', 'each', 'options', 'update', 'auto', 'edited', 'hold', 'random=250', limit=900)
for name in 'coarse in place of turn', 'held':
    picture(out / f'{name}.png')
run('kept_choices.py', 'options', 'hold', scale='1.5', limit=400)
out = run('../UPD-134/residual_names.py', 'curves', 'others', 'again', 'names', limit=900)
picture(out / 'one A and two datasets B.png')
run('../UPD-131/held_colors.py', 'which', 'colors', limit=500)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
