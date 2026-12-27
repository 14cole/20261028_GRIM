"""What GRIM says when datasets A and B have no common sample (UPD-137) on Windows: on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-126' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nrun('../PC_27f42d0b/iq_views.py'")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(Path(__file__).resolve().parent)!r})', 1), str(pattern), 'exec'))

out = run('nothing_common.py', 'hold', 'looks', limit=400)
for name in 'hold, nothing in common', 'I-Q overlay A - B, nothing in common', 'Windows Classic, Phase residual A − B, a long name':
    picture(out / f'{name}.png')
run('nothing_common.py', 'pairs', limit=900)
run('nothing_common.py', 'selected', limit=900)
run('../UPD-135/kept_choices.py', 'options', 'update', 'hold', 'random=150', limit=700)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
