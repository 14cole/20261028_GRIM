"""sloped_bands.py CHECKOUT SEED SECONDS [levels GHZ]: rockets with one to three bands whose front and rear faces are sloped, each a solid of its own that
reaches into the tube by 0.003 to 4 mm. The outline that "Solve the round body with GHOST" finds against the true one (the two drawn as one).
levels GHZ: the levels with the check box as well, against GHOST's exact solution of the true outline (a few rockets only)."""
import sys
import time

sys.argv[1:], wanted = sys.argv[1:4], sys.argv[4:]
TREE, SEED, SECONDS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
sys.dont_write_bytecode = True
sys.path[:0] = [TREE, TREE + '/tools/GHOST', __file__.rsplit('/orchestration/', 1)[0] + '/orchestration/cross_review/results/fifth_round/scripts/po_solids']
from lvl import *

rng, start, told, longest = np.random.default_rng(SEED), time.time(), {}, 0.


def true_radius(outline, level):
    """the largest radius of this outline at these heights"""
    r, z = np.asarray(outline, float).T
    low, high = np.minimum(z[:-1], z[1:]), np.maximum(z[:-1], z[1:])
    part = np.clip((level[:, None] - z[:-1]) / np.where(z[1:] == z[:-1], 1, z[1:] - z[:-1]), 0, 1)
    return np.where((level[:, None] >= low) & (level[:, None] <= high), r[:-1] + part * (r[1:] - r[:-1]), 0).max(1)


number = 0
while time.time() - start < SECONDS:
    length, radius, sides = rng.uniform(1., 3.), rng.uniform(.05, .15), int(rng.choice([36, 48, 72]))
    nose = ogive(length, radius, rng.uniform(.15, .4) * length)
    body = [*nose, (radius, 0), (0, 0)]
    at, bands, solids = .03 * length, [], [rev(body, sides, rng.uniform(0, 5))]
    for _ in range(int(rng.integers(1, 4))):
        long, high, into = rng.uniform(.01, .08) * length, 10 ** rng.uniform(-3, -1.6), 10 ** rng.uniform(-5.5, -2.4)
        slopes = rng.uniform(.5, 4, 2) * high
        slopes *= min(1., .45 * long / slopes.max())
        if at + long > .55 * length:
            break
        # The sloped faces go on into the tube with the same slope.
        inner = [(radius - into, at - slopes[0] * into / high), (radius + high, at + slopes[0]), (radius + high, at + long - slopes[1]), (radius - into, at + long + slopes[1] * into / high)]
        solids.append(rev([*inner, inner[0]], int(rng.choice([sides, 60])), rng.uniform(0, 5)))
        bands.append(((radius, at), (radius + high, at + slopes[0]), (radius + high, at + long - slopes[1]), (radius, at + long)))
        at += long + rng.uniform(.03, .1) * length
    line = [*nose]
    for band in bands[::-1]:
        line += band[::-1]
    line += [(radius, 0), (0, 0)]
    triangles = np.concatenate(solids)
    if rng.random() < .3:
        triangles = triangles.astype(np.float32).astype(float)
    begun = time.time()
    try:
        found = rb.find_round_body(MeshShape(triangles).triangles)
        if found is None:
            result = 'not found'
        else:
            level = np.linspace(.002, .998, 1500) * length
            level = level[np.abs(level[:, None] - np.array([p[1] for band in bands for p in band])).min(1) > 2e-4 * length]
            outline = found.outline.copy()
            if outline[0, 1] > outline[-1, 1]:
                outline = outline[::-1]
            outline[:, 1] += float(found.foot @ [0, 0, 1])
            off = np.abs(true_radius(outline, level) - true_radius(line, level)).max()
            result = 'right' if off < 4e-4 * length + radius * (1 - np.cos(np.pi / sides)) else 'OFF'
            if result == 'OFF':
                print(f'   {number}: OFF by {1e3 * off:.2f} mm, length {length:.2f} m, radius {1e3 * radius:.0f} mm, bands', [tuple(np.round(1e3 * np.array(p), 2)) for p in bands[0]])
    except Exception as error:
        result = type(error).__name__ + ': ' + str(error)[:60]
    longest = max(longest, time.time() - begun)
    told[result] = told.get(result, 0) + 1
    if wanted and result == 'right' or wanted and 'not' in result:
        ghz = float(wanted[1])
        az = np.arange(0, 181, 5.)
        try:
            tell(f'{TREE.split("/")[-1]} {number}: {len(bands)} bands, {ghz:g} GHz', fields(triangles, ghz, az), exact(line, ghz, az), az)
        except Exception as error:
            print('  ', number, 'the run stops:', str(error)[:160])
    number += 1
print(f'=== {TREE.split("/")[-1]} seed {SEED}: {number} rockets, longest search {longest:.1f} s:', told)
