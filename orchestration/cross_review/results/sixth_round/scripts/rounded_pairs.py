"""rounded_pairs.py CHECKOUT SEED COUNT: round bodies with one true joint (0.2 in deep) and the same body without it, drawn with other points (30 to 120 on the nose) and stored to a last decimal.
How many gaps does gap_places find, which of the two files counts as the one with the gap, and how deep are the false places in units of the last decimal? No files, so many bodies fit in a minute."""
import sys, collections
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.assembly.calculation import ring_gaps as g
IN = .0254; rng = np.random.default_rng(int(sys.argv[2]))


def skin(z, L, R, nose, tail, end):
    rho = (R*R+nose*nose)/(2*R)
    return np.where(z < nose, np.sqrt(np.maximum(rho**2-(nose-np.minimum(z, nose))**2, 0))+R-rho, np.where(z > L-tail, R-(R-end)*(np.clip(z-L+tail, 0, None)/tail)**2, R))


def draw(shape, points, joint, step, even):
    L, R, nose, tail, end = shape; z = np.r_[nose*(np.linspace(0, 1, points) if even else 1-np.cos(np.linspace(0, np.pi/2, points))), np.linspace(L-tail, L, points//2)]; rho = skin(z, *shape)
    if joint: at, wide, deep = joint; here = skin(np.array(at), *shape); z = np.r_[z, at, at, at+wide, at+wide]; rho = np.r_[rho, here, here-deep, here-deep, here]
    order = np.argsort(z, kind='stable'); out = np.stack([rho[order], L/2-z[order]], 1); out = np.round(out/step)*step if step else out
    out[0, 0] = 0; out = np.r_[out, [[0, out[-1, 1]]]]; return out[np.r_[True, np.any(np.diff(out, axis=0) != 0, axis=1)]]


for name, step in (('exact', 0.), ('0.01 mm', 1e-5), ('0.0001 in', 1e-4*IN), ('0.001 in', 1e-3*IN), ('0.1 mm', 1e-4), ('0.01 in', 1e-2*IN), ('1 mm', 1e-3)):
    counts = collections.Counter(); swapped = 0; deepest = []
    for case in range(int(sys.argv[3])):
        L = rng.uniform(.5, 5.); shape = (L, L*rng.uniform(.04, .08), L*rng.uniform(.2, .35), L*rng.uniform(.08, .15), L*.03); a, b = (int(v) for v in rng.integers(30, 120, 2)); even = bool(rng.integers(2))
        pair = draw(shape, a, (L*rng.uniform(.45, .7), .5*IN, .2*IN), step, even), draw(shape, b, None, step, even)
        for first, second in (pair, pair[::-1]):
            found = g.gap_places(first, second); counts[len(found)] += 1; ring = object.__new__(g.RingGap); ring.outlines, ring.gaps = [first, second], found
            swapped += ring.is_cut_in() != (first is pair[0]); deepest += [each['depth'] for each in found if each['depth'] < .5*.2*IN]
    print(f"  {name:>9}: gaps found {dict(sorted(counts.items()))}; taken for the wrong file {swapped} of {2*int(sys.argv[3])}; false places at most {max(deepest, default=0)*1e3:.3f} mm deep" + (f" = {max(deepest, default=0)/step:.2f} units" if step else ''), flush=True)
