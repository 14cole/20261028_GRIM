"""overlaps_random.py CHECKOUT SEED SECONDS: lines drawn at random along guide curves on a plate, a tube and an ogive (inches). How much two of them share is known, so:
is a shared stretch refused, with its length, and does everything else build? Then: small angles, lines close beside each other, and the time for many points.
Start from any folder, without PYTHONPATH."""
import sys, time
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.assembly.calculation.mirrored_placements import shared_stretch
rng = np.random.default_rng(int(sys.argv[2])); LIMIT = .001/.0254            # a line may be 1 mm off the skin
unit = lambda v: v/np.linalg.norm(v, axis=-1, keepdims=True)


def plate(kind, a):
    x0, y0, turn = rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 2*np.pi); c, s = np.cos(turn), np.sin(turn); wave, high = rng.uniform(8, 40), rng.uniform(.2, 3) if kind else 0.
    def at(t): u, v = t, high*np.sin(2*np.pi*t/wave); return np.stack([x0+c*u-s*v, y0+s*u+c*v, 0*t+a], -1)
    return at, lambda t: np.tile([0., 0, 1], (len(t), 1)), 40.


def tube(kind, a):
    r, start, z0 = rng.uniform(3, 15), rng.uniform(0, 2*np.pi), rng.uniform(-40, 0); pitch = (np.inf, 0., rng.uniform(.3, 3))[kind]          # along, around, a helix
    if kind == 0: at = lambda t: np.stack([0*t+r*np.cos(start), 0*t+r*np.sin(start), z0+t], -1); out = lambda t: np.tile([np.cos(start), np.sin(start), 0], (len(t), 1)); return at, out, 40.
    slope = 1/np.hypot(1, pitch); turn = lambda t: start+t*slope/r
    return (lambda t: np.stack([r*np.cos(turn(t)), r*np.sin(turn(t)), z0+pitch*slope*t], -1)), (lambda t: np.stack([np.cos(turn(t)), np.sin(turn(t)), 0*t], -1)), min(40., .9*2*np.pi*r/slope)


def ogive(kind, a):
    length, big = rng.uniform(20, 40), rng.uniform(3, 6); bend = (big**2+length**2)/(2*big); start = rng.uniform(0, 2*np.pi); whole = np.arcsin(length/bend)          # along the skin from the tip
    def at(t): v = t/bend; rho = big-bend*(1-np.cos(whole-v)); z = bend*np.sin(whole-v); return np.stack([rho*np.cos(start), rho*np.sin(start), z], -1)
    def out(t): v = whole-t/bend; return np.stack([np.cos(v)*np.cos(start), np.cos(v)*np.sin(start), np.sin(v)], -1)
    return at, out, whole*bend


def drawn(name, guide, first, last, count, part='seam', back=False, side=1.):
    at, out, _ = guide; t = np.sort(np.r_[first, last, rng.uniform(first, last, count)]); t = t[::-1] if back else t; p, n = at(t), side*unit(out(t))
    return [dict(line_id=name, dataset_id=part, **{f'{v}{e}{k}' if v == 'n' else f'{k}{e}': float((n if v == 'n' else p)[i+e-1][j]) for v in 'pn' for e in (1, 2) for j, k in enumerate('xyz')}) for i in range(len(t)-1)]


def steps(guide, first, last, off):
    """so many points that the straight pieces stay within `off` of the curve"""
    at = guide[0]; t = np.linspace(first, last, 400); p = at(t); bend = np.linalg.norm(np.diff(p, 2, axis=0), axis=1).max()/(t[1]-t[0])**2; return int(np.ceil((last-first)*np.sqrt(max(bend, 1e-9)/(8*off))*3))+1


count = {}; wrong = []; told, odd = [], []; worst = 0.; end = time.time()+float(sys.argv[3])
while time.time() < end:
    shape, kind = (plate, tube, ogive)[rng.integers(3)], int(rng.integers(3)); kind = min(kind, 1) if shape is plate else kind; guide = shape(kind, rng.uniform(-10, 10)); whole = guide[2]; off = LIMIT*rng.choice([.05, .3, .9])
    case = rng.choice(['share', 'share', 'meet', 'apart', 'other response', 'other side', 'itself', 'inside'])
    one, two = sorted(rng.uniform(.1, .9, 2)*whole); two = max(two, one+2.); two = min(two, whole*.98); most = min(two-one, whole-two)
    shared = {'share': min(most*.98, float(np.exp(rng.uniform(np.log(.01), np.log(10))))), 'meet': 0., 'apart': -rng.uniform(.01, 1), 'other response': most*.5, 'other side': most*.5, 'itself': most*.5, 'inside': 0.}[case]
    if most < .3: continue
    n = lambda a, b: steps(guide, a, b, off)
    if case == 'inside': a, b = sorted(rng.uniform(one, two, 2)); b = max(b, a+.3); shared = min(b, two)-a; ranges = (one, two), (a, min(b, two))
    else: ranges = (one, two), (two-shared, min(whole, two-shared+rng.uniform(1.05, 3)*max(abs(shared), 1.)))
    if ranges[1][1]-ranges[1][0] < .2: continue
    back = bool(rng.integers(2)); first = drawn('one', guide, *ranges[0], n(*ranges[0]))
    second = drawn('one' if case == 'itself' else 'two', guide, *ranges[1], n(*ranges[1]), part='other' if case == 'other response' else 'seam', back=back, side=-1. if case == 'other side' else 1.)
    rows = first+second if rng.integers(2) or case == 'itself' else second+first
    found = shared_stretch(rows, {'seam': 'A', 'other': 'B'}, LIMIT); same = 1e-4*max(abs(r[k]) for r in rows for k in ('x1', 'y1', 'z1', 'x2', 'y2', 'z2')); short = min(r[1]-r[0] for r in ranges)
    let = max(10*same, min(LIMIT, .01*short)); must = case in ('share', 'itself', 'inside') and shared > 1.3*let+2*LIMIT; may = case in ('share', 'itself', 'inside') and shared > .5*let
    ok = bool(found) if must else (True if may else not found); count.setdefault((case, shape.__name__, kind), [0, 0, 0]); c = count[case, shape.__name__, kind]; c[0] += 1; c[1] += bool(found); c[2] += not ok
    if found and must and shared > 1:
        share = found[2]/shared; told.append(share); worst = max(worst, abs(share-1))
        if abs(share-1) > .1: odd.append((case, shape.__name__, kind, round(shared, 3), round(found[2], 3), round(off/LIMIT, 2)))
    if not ok: wrong.append((case, shape.__name__, kind, round(shared, 4), round(off/LIMIT, 2), round(let, 4), found and (found[0], found[1], round(found[2], 4))))
for key in sorted(count): print('  %-16s %-6s %d: %5d cases, %5d refused, %d wrong' % (*key, *count[key]))
print('length told over the true one, of %d stretches above 1 in: lowest, 1st, 50th, 99th percentile, highest' % len(told), np.round(np.percentile(told, [0, 1, 50, 99, 100]), 3), '; more than 10%% off: %d,' % len(odd), {k: sum(o[:3] == k for o in odd) for k in sorted({o[:3] for o in odd})}, sorted(odd, key=lambda o: -abs(o[4]/o[3]-1))[:6]); print('=== seed', sys.argv[2], sum(c[0] for c in count.values()), 'cases,', len(wrong), 'wrong', wrong[:8])


def straight(name, p, q, points=2): t = np.linspace(0, 1, points)[:, None]; at = np.array(p)+(np.array(q)-p)*t; return [dict(line_id=name, dataset_id='seam', x1=a[0], y1=a[1], z1=a[2], x2=b[0], y2=b[1], z2=b[2], n1x=0., n1y=0., n1z=1., n2x=0., n2y=0., n2z=1.) for a, b in zip(at, at[1:])]


tells = lambda rows: (lambda f: f'refused, {f[2]:.3f} in' if f else 'builds')(shared_stretch(rows, {'seam': 'A'}, LIMIT)); print('vehicle 100 in long, flat skin, two lines of 20 in:')
for angle in (1, 2, 4, 5, 6, 8, 12, 14, 20, 90): d = np.radians(angle); way = np.array([20*np.cos(d), 20*np.sin(d), 0.]); print(f'  angle {angle:2d} deg: meeting at an end {tells(straight("a", (50., 0, 0), (30., 0, 0))+straight("b", (50., 0, 0), np.array([50., 0, 0])-way))}; crossing {tells(straight("a", (50., 0, 0), (30., 0, 0))+straight("b", np.array([40., 0, 0])-way/2, np.array([40., 0, 0])+way/2))}')
for beside in (0, .002, .004, .006, .01, .02, .05): print(f'  {beside:.3f} in beside each other: {tells(straight("a", (50., 0, 0), (30., 0, 0))+straight("b", (50., beside, 0), (30., beside, 0)))}; the same with the second in 200 steps: {tells(straight("a", (50., 0, 0), (30., 0, 0))+straight("b", (50., beside, 0), (30., beside, 0), 201))}')
for points in (1000, 10000, 50000):
    rows = [r for k in range(10) for r in straight(f'l{k}', (50., k, 0), (-50., k, 0), points//10+1)]; start = time.perf_counter(); answer = tells(rows); print(f'  {points} segments in ten lines: {answer}, {time.perf_counter()-start:.2f} s')
