"""door_corners.py CHECKOUT SEED SECONDS: seams that end at doors with rounded corners, on a flat skin and on a tube.
A seam comes in along the line of the door's straight edge and ends where that edge begins (nothing drawn twice), before it, or runs on along the edge by a known length.
Two doors side by side: with a gap, or with one common edge, straight or curved, drawn with points of its own. How often is a real overlap refused, and everything else accepted?
Start from any folder, without PYTHONPATH. Lengths in inches."""
import sys, time
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.assembly.calculation.mirrored_placements import shared_stretch
rng = np.random.default_rng(int(sys.argv[2])); LIMIT = .001/.0254; MM = 1/25.4

def door(r, n, wide, high):
    """closed outline from (0, 0) = where the lower straight edge begins, n pieces for each corner; its left lower corner lies at x < 0"""
    turn = np.linspace(-np.pi/2, 0, n+1); path = [(0., 0.)]
    for cx, cy, first in ((wide, r, 0), (wide, high-r, 90), (0., high-r, 180), (0., r, 270)): a = turn+np.deg2rad(first); path += [(cx+r*np.cos(q), cy+r*np.sin(q)) for q in a]
    path = np.array(path); return np.concatenate([path[:1], path[1:][np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-9]])

def rows(name, uv, skin, back, digits):
    """from the flat drawing (u along, v across) onto the skin"""
    uv = uv[::-1] if back else uv; radius, x0, a0 = skin
    if radius: a = a0+uv[:, 1]/radius; p = np.stack([x0+uv[:, 0], radius*np.cos(a), radius*np.sin(a)], 1); n = np.stack([0*a, np.cos(a), np.sin(a)], 1)
    else: c, s = np.cos(a0), np.sin(a0); p = np.stack([x0+c*uv[:, 0]-s*uv[:, 1], 40+s*uv[:, 0]+c*uv[:, 1], np.full(len(uv), 5.)], 1); n = np.tile([0., 0, 1], (len(uv), 1))
    if digits is not None: p = np.round(p*(25.4 if digits == 1 else 1), digits)/(25.4 if digits == 1 else 1)
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-9]; p, n = p[keep], n[keep]
    return [dict(line_id=name, dataset_id='seam', **{f'{k}{e}': float(p[i+e-1][j]) for e in (1, 2) for j, k in enumerate('xyz')}, **{f'n{e}{k}': float(n[i+e-1][j]) for e in (1, 2) for j, k in enumerate('xyz')}) for i in range(len(p)-1)]

count = {}; wrong = []; told = []; missed = []; told_wrong = []; end = time.time()+float(sys.argv[3])
while time.time() < end:
    r, n = float(np.exp(rng.uniform(np.log(12), np.log(250))))*MM, int(rng.choice([4, 6, 8, 10, 12, 18, 30, 45, 90])); wide, high = rng.uniform(4, 40, 2)+2*r; wide -= 2*r
    skin = (rng.choice([0., rng.uniform(6, 40)]), rng.uniform(-100, 100), rng.uniform(0, 2*np.pi)); digits = [None, None, 4, 1][rng.integers(4)]; case = rng.choice(['ends at the corner', 'ends before', 'runs on', 'side by side', 'gap between', 'crosses', 'curved edge'])
    if skin[0] and high > 2.5*skin[0]: continue
    one = door(r, n, wide, high); shift = rng.integers(len(one)-1); one = np.concatenate([one[shift:-1], one[:shift+1]]) if rng.integers(2) else one; over = 0.
    if case in ('ends at the corner', 'ends before', 'runs on'):
        over = {'ends at the corner': 0., 'ends before': -rng.uniform(0, 3), 'runs on': float(np.exp(rng.uniform(np.log(.05), np.log(.95*wide))))}[case]; long = rng.uniform(3, 60); u = np.linspace(-long, over, int(rng.choice([2, 3, 20, 200]))); two = np.stack([u, 0*u], 1)
    elif case == 'crosses': u = np.linspace(-5., 5., 11); two = np.stack([u*0+rng.uniform(.2, .8)*wide, u], 1)
    elif case == 'curved edge':       # two panels with a curved common edge: v = bump(u), each drawn with points of its own
        if wide < 6: continue
        bend = rng.uniform(.3, 2.); edge = lambda u: bend*np.sin(np.pi*u/wide); k = int(rng.integers(12, 80)); u = np.sort(np.r_[0, wide, rng.uniform(0, wide, k)]); over = wide
        one = np.r_[np.stack([u, edge(u)], 1), [[wide, high+5], [0, high+5], [0, 0]]]; u = np.sort(np.r_[0, wide, rng.uniform(0, wide, k+3)]); two = np.r_[np.stack([u, edge(u)], 1), [[wide, -4], [0, -4], [0, 0]]]
    else:
        r2 = r*rng.uniform(.6, 1); two = door(r2, n, wide+rng.uniform(-.3, .3)*wide*0, rng.uniform(4, 20)+2*r2); two[:, 1] *= -1; over = wide if case == 'side by side' else 0.
        if case == 'gap between': two[:, 1] -= rng.uniform(.06, .5)
    list_of = rows('a', one, skin, bool(rng.integers(2)), digits)+rows('b', two, skin, bool(rng.integers(2)), digits); list_of = list_of if rng.integers(2) else sorted(list_of, key=lambda q: q['line_id'] != 'b')
    same = 1e-4*max(abs(q[k]) for q in list_of for k in ('x1', 'y1', 'z1', 'x2', 'y2', 'z2')); lengths = [sum(np.linalg.norm([q[f'{k}2']-q[f'{k}1'] for k in 'xyz']) for q in list_of if q['line_id'] == w) for w in 'ab']; let = max(10*same, min(LIMIT, .01*min(lengths)))
    found = shared_stretch(list_of, {'seam': 'A'}, LIMIT); must, may = over > 1.3*let+.02, over > .7*let; ok = bool(found) if must else (True if may else not found)
    c = count.setdefault((case, 'tube' if skin[0] else 'flat'), [0, 0, 0]); c[0] += 1; c[1] += bool(found); c[2] += not ok
    if found and must: told.append(found[2]/over)
    if must and not found: missed.append(over)
    if found and not may: told_wrong.append(found[2]/let)
    if not ok: wrong.append((case, 'tube' if skin[0] else 'flat', f'corner radius {r/MM:.0f} mm in {n} pieces', f'shares {over:.3f} in', f'allowed {let:.3f}', f'same {same:.4f}', 'rounded' if digits is not None else 'exact', found and round(found[2], 3)))
print(str(TREE)[-4:], 'seed', sys.argv[2])
for key in sorted(count): print('  %-20s %-5s %5d cases, %5d refused, %d wrong' % (*key, *count[key]))
print('  length told over the true one (lowest, median, highest):', np.round(np.percentile(told, [0, 50, 100]), 3)); print(f'  overlaps missed: {len(missed)}, the longest {max(missed, default=0):.2f} in; refused though nothing is drawn twice: {len(told_wrong)}, at most {max(told_wrong, default=0):.1f} times the allowed length')
if len(sys.argv) > 4: print('  wrong:', len(wrong), *wrong[:8], sep='\n    ')
