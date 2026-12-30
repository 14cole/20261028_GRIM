"""compare_rings.py BEFORE.log NOW.log: two prints of ring_at_joint.py, mix by mix. How many mixes get better or worse against GHOST's exact solution, and by how much?"""
import re, sys
import numpy as np
LINE = re.compile(r'([\d.]+) GHz, ([\d.]+) mm, upper tube (\S+)\s+lower (\S+)\s+ring (\S+)\s+(above|below) the joint: several +([\d.]+)%, one +([\d.]+)%; 0 to 60 degrees +([\d.]+)%, +([\d.]+)%')
read = lambda name: {m[:6]: np.array(m[6:], float) for m in LINE.findall(open(name, encoding='utf-8', errors='replace').read())}
a, b = map(read, sys.argv[1:3])
assert a and set(a) == set(b), (len(a), len(b), len(set(a) & set(b)))
for (ghz, thick), keys in {(k[0], k[1]): [j for j in a if j[:2] == k[:2]] for k in a}.items():
    A, B = np.array([a[k] for k in keys]), np.array([b[k] for k in keys])
    assert np.abs(A[:, [1, 3]] - B[:, [1, 3]]).max() < .11, 'the one solid must be the same'
    print(f'{ghz} GHz, ring {thick} mm, {len(keys)} mixes: looks within 3 dB, several solids before {A[:, 0].mean():.1f}%, now {B[:, 0].mean():.1f}%, one solid {A[:, 1].mean():.1f}%; '
          f'0 to 60 degrees {A[:, 2].mean():.1f}, {B[:, 2].mean():.1f}, {A[:, 3].mean():.1f}%')
    d = B[:, 2] - A[:, 2]
    print(f'   0 to 60 degrees: {np.sum(d > 1)} mixes better by up to {d.max():.1f} points, {np.sum(d < -1)} worse by up to {-d.min():.1f}, {np.sum(np.abs(d) <= 1)} the same; '
          f'mean distance to the one solid {np.abs(A[:, 2] - A[:, 3]).mean():.1f} before, {np.abs(B[:, 2] - B[:, 3]).mean():.1f} now')
    for i in np.argsort(d)[:3].tolist() + np.argsort(d)[-2:].tolist():
        k = keys[i]; print(f'      upper {k[2]}, lower {k[3]}, ring {k[4]} {k[5]} the joint: {A[i, 2]:.1f} -> {B[i, 2]:.1f}% (one solid {A[i, 3]:.1f}%); all looks {A[i, 0]:.1f} -> {B[i, 0]:.1f}%')
