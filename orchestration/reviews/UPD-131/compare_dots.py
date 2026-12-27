"""compare_dots.py BEFORE AFTER   the pictures that held_colors.py wrote for two versions (dots.npz), dot for dot"""
import sys
import numpy as np
before, after = (np.load(path) for path in sys.argv[1:3])
print('only in one:', sorted(set(before.files) ^ set(after.files)))
for name in before.files:
    one, two = before[name].astype(int), after[name].astype(int)
    changed = -1 if one.shape != two.shape else int((np.abs(one - two).max(axis=-1) > 0).sum())
    print(f'{"the same" if not changed else f"{changed} dots differ":>22}  {name}')
