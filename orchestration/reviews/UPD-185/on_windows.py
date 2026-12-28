"""UPD-185 on Windows, with its own letters: the arrow of Sector Stats in every theme at three scales, and the rows of plot buttons at every width. on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parents[1] / 'UPD-182' / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\ncalls = [")[0], str(pattern), 'exec'))

for scale in ('1', '1.25', '1.5'):                                 # one after the other: each uses the width of the whole screen
    show(*window('../UPD-185/arrow.py', f'arrow {scale}', scale=scale))
for folder, names in (('arrow 1', ('Dark', 'Windows_Classic')), ('arrow 1.5', ('Neutral_Dark',))):
    for name in names:
        path = shots / folder / f'{name}.png'
        if path.is_file():
            print('===', folder, name)
            picture(path)
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
