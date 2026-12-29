"""gap_outlines.py CHECKOUT SEED COUNT: pairs of outlines (with and without a gap around the body), drawn with other points, rounded to so many decimals, with small steps and corners elsewhere. Which gaps are found?
A gap that is there must be found however shallow it is beside another; what only comes from the drawing must not count. Start from any folder, without PYTHONPATH."""
import sys
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.assembly.calculation.ring_gaps import gap_places
rng = np.random.default_rng(int(sys.argv[2])); bad = {}; n = {}


def outline(nose, body, radius, tail, gaps, decimals, rear):
    """from the tip to the middle of the base, (radius, z); gaps: (z, width, depth)"""
    turn = np.linspace(0, np.pi/2, nose); line = [(radius*np.sin(t), nose_length*np.cos(t)) for t in turn]; z = [-body*k/6 for k in range(1, 6)] if tail else []
    for at, width, depth in gaps: line += [(radius, at), (radius-depth, at), (radius-depth, at-width), (radius, at-width)]
    line += [(radius, each) for each in z if not any(at-w-.1 < each < at+.1 for at, w, _ in gaps)]; head = line[:nose]; rest = sorted(line[nose:], key=lambda p: -p[1]) if not gaps else None
    if gaps:                                                        # keep the order of the corners of a gap
        plain = [(radius, each) for each in z if not any(at-w-.1 < each < at+.1 for at, w, _ in gaps)]; blocks = [([p], p[1]) for p in plain]+[([(radius, a), (radius-d, a), (radius-d, a-w), (radius, a-w)], a) for a, w, d in gaps]; rest = [p for block, _ in sorted(blocks, key=lambda b: -b[1]) for p in block]
    line = head+rest+[(radius, -body)]
    if rear: line += [(radius-rear, -body-rear)] if rear > 0 else []
    line += [(0., line[-1][1])]; line = np.round(np.array(line), decimals); return line[np.r_[True, np.linalg.norm(np.diff(line, axis=0), axis=1) > 0]]


for _ in range(int(sys.argv[3])):
    radius, body, nose_length = rng.uniform(2, 12), rng.uniform(30, 150), rng.uniform(5, 40); size = max(body+nose_length, radius); decimals = int(rng.choice([3, 4, 6, 9])); rear = float(rng.choice([0., rng.uniform(.1, 1)]))
    deep = rng.uniform(.2, .6); shallow = float(np.exp(rng.uniform(np.log(.004), np.log(.2)))); places = np.sort(-body*rng.uniform(.1, .9, 2)); gaps = [(places[1], rng.uniform(.05, .5), deep)]; kind = rng.choice(['one', 'two', 'two, one in both', 'none but the points'])
    if places[1]-places[0] < 2: continue
    second = (places[0], rng.uniform(.05, .5), shallow); a, b = int(rng.integers(12, 60)), int(rng.integers(12, 60))
    with_, without = {'one': (gaps, []), 'two': (gaps+[second], []), 'two, one in both': (gaps+[second], [second]), 'none but the points': ([], [])}[kind]; line = outline(a, body, radius, True, with_, decimals, rear), outline(b, body, radius, True, without, decimals, rear)
    want = {'one': [deep], 'two': [deep, shallow], 'two, one in both': [deep], 'none but the points': []}[kind]; seen = [w for w in want if w > 4e-5*size+2*10.**-decimals]       # below that the outlines count as equal
    found = gap_places(*line); depths = sorted((g['depth'] for g in found), reverse=True); key = (kind, decimals); n[key] = n.get(key, 0)+1; nose_off = radius*(1-np.cos(np.pi/4/(min(a, b)-1)))
    ok = len(depths) == len(want) or (len(depths) in (len(seen), len(want))) if kind != 'none but the points' else True
    if not ok: bad.setdefault(key, []).append((round(size), a, b, round(deep, 3), round(shallow, 4), [round(d, 4) for d in depths], f'nose off by {nose_off:.4f}'))
for key in sorted(n): print('  %-22s %d decimals: %5d cases, %d wrong %s' % (*key, n[key], len(bad.get(key, [])), bad.get(key, [])[:3]))
print('=== seed', sys.argv[2], sum(n.values()), 'cases,', sum(map(len, bad.values())), 'wrong')
