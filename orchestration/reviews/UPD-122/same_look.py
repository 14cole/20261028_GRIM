"""UPD-122: do two folders of every_tab.py show the same? same_look.py BEFORE AFTER"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.image import imread

a, b = map(Path, sys.argv[1:3])
names = sorted({f.name for f in a.glob('*.png')} | {f.name for f in b.glob('*.png')})
same = 0
for name in names:
    if not (a / name).exists() or not (b / name).exists():
        print('ONLY ON ONE SIDE', name)
        continue
    one, two = imread(a / name), imread(b / name)
    if one.shape != two.shape:
        print('OTHER SIZE', name, one.shape, two.shape)
    elif np.array_equal(one, two):
        same += 1
    else:
        rows, columns = np.nonzero(np.abs(one - two).max(axis=-1))
        print(f'DIFFERENT {name}: {len(rows)} dots, rows {rows.min()} to {rows.max()}, columns {columns.min()} to {columns.max()}')
print(f'{same} of {len(names)} pictures are the same dot for dot')
one, two = (json.loads((f / 'texts.json').read_text(encoding='utf-8')) for f in (a, b))
other = {k: (sorted(set(one.get(k, [])) - set(two.get(k, []))), sorted(set(two.get(k, [])) - set(one.get(k, [])))) for k in {**one, **two} if one.get(k) != two.get(k)}
print(sum(map(len, one.values())), 'and', sum(map(len, two.values())), 'texts;', 'all the same' if not other else json.dumps(other, indent=1, ensure_ascii=False)[:3000])
