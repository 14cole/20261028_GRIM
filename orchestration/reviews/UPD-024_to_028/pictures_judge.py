"""pictures_judge.py BASE NEW: which plot types look different, and which depend on the plot drawn before."""
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

base, new = (Path(one) for one in sys.argv[1:3])
a, b = (json.loads((one / 'pictures.json').read_text(encoding='utf-8')) for one in (base, new))
for number, kind in enumerate(a['names']):
    seen = [Counter(key for pair, key in one['pairs'].items() if pair.endswith(f'> {kind}')) for one in (a, b)]
    text = f'{len(seen[0])} and {len(seen[1])} different pictures'
    same = seen[0].keys() == seen[1].keys()
    if not same:
        first, second = (np.asarray(Image.open(folder / f'{number:02d}_{counts.most_common(1)[0][0]}.png')).astype(int)
                         for folder, counts in zip((base, new), seen) )
        text += (f'; the usual one differs in {np.mean((first != second).any(axis=-1)):.2%} of the pixels'
                 if first.shape == second.shape else f'; sizes {first.shape} and {second.shape}')
    files = [folder / f'{number:02d}_export.png' for folder in (base, new)]
    if all(file.exists() for file in files):
        first, second = (np.asarray(Image.open(file)).astype(int) for file in files)
        text += ' | exported file ' + (f'{first.shape[1]} x {first.shape[0]} -> {second.shape[1]} x {second.shape[0]}' if first.shape != second.shape
                                       else f'differs in {np.mean((first != second).any(axis=-1)):.2%}' if (first != second).any() else 'the same')
    print(f'{"same     " if same else "DIFFERENT"} {kind:32s} {text}')
