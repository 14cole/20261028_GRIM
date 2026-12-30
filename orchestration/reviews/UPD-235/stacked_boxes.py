"""stacked_boxes.py CHECKOUT SEED SECONDS [GHZ=1.5] [only=NUMBER]: two to four boxes that touch with their faces, set back or standing out by 0.3 to 30 mm in every direction, each a solid of its own,
against the same shape as one solid (PO alone, bare metal, without bounces). Steps in two and three directions meet at the corners here, which bodies of revolution do not have."""
import sys
import time
import warnings

warnings.simplefilter('ignore')
sys.dont_write_bytecode = True
TREE, SEED, SECONDS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
GHZ = next((float(a[4:]) for a in sys.argv if a.startswith('GHZ=')), 1.5)
ONLY = next((int(a[5:]) for a in sys.argv if a.startswith('only=')), None)
sys.path[:0] = [TREE, TREE + '/tools/GHOST']
import numpy as np

from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape


def skin(filled, places):
    """The outside of these grid cells: two triangles for each open side of a cell, turned outward."""
    found, full = [], np.pad(filled, 1)
    for axis in range(3):
        for way in (0, 1):
            beside = np.roll(full, -1 if way else 1, axis)[1:-1, 1:-1, 1:-1]
            for cell in np.argwhere(filled & ~beside):
                one, two = (axis + 1) % 3, (axis + 2) % 3
                corners = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.empty(3)
                    p[axis], p[one], p[two] = places[axis][cell[axis] + way], places[one][cell[one] + a], places[two][cell[two] + b]
                    corners.append(p)
                if not way:
                    corners.reverse()
                found += [[corners[0], corners[1], corners[2]], [corners[0], corners[2], corners[3]]]
    return np.array(found)


def pinched(filled):
    """Whether two cells meet only at an edge or a corner: not a body that one solid can have."""
    full = np.pad(filled, 1).astype(int)
    for axis in range(3):
        a = np.moveaxis(full, axis, 0)
        four = np.stack([a[:, :-1, :-1], a[:, 1:, :-1], a[:, 1:, 1:], a[:, :-1, 1:]])
        if ((four.sum(0) == 2) & (four[0] == four[2])).any():
            return True
    eight = np.stack([full[i:full.shape[0] - 1 + i, j:full.shape[1] - 1 + j, k:full.shape[2] - 1 + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    return bool((((eight.sum(0) == 2) & np.any([(eight[n] == 1) & (eight[7 - n] == 1) for n in range(4)], axis=0))
                 | ((eight.sum(0) == 6) & np.any([(eight[n] == 0) & (eight[7 - n] == 0) for n in range(4)], axis=0))).any())


def body(rng):
    """The solids, the same as one, and what was drawn; None if this try is no such body."""
    places, wide = [], []
    for _ in range(3):
        count = int(rng.integers(2, 5))
        large = np.zeros(count, bool)
        large[rng.integers(count)] = True
        large |= rng.random(count) < .2
        steps = np.where(large, rng.uniform(.06, .3, count), 10 ** rng.uniform(-3.5, -1.5, count))
        places.append(np.r_[0., np.cumsum(steps)])
        wide.append(large)
    shape, own = tuple(len(p) - 1 for p in places), []
    whole = np.zeros(shape, bool)
    for _ in range(60):
        low = np.array([rng.integers(0, n) for n in shape])
        high = np.array([rng.integers(a + 1, n + 1) for a, n in zip(low, shape)])
        if not all(large[a:b].any() for large, a, b in zip(wide, low, high)):
            continue
        box = np.zeros(shape, bool)
        box[tuple(slice(a, b) for a, b in zip(low, high))] = True
        if (box & whole).any():
            continue
        if own:
            touching = sum(np.minimum(np.roll(np.pad(box, 1), way, axis)[1:-1, 1:-1, 1:-1], whole).sum() for axis in range(3) for way in (-1, 1))
            if not touching:
                continue
        own.append((box, low, high))
        whole |= box
        if len(own) == 4 or len(own) >= 2 and rng.random() < .4:
            break
    if len(own) < 2 or pinched(whole):
        return None
    solids = []
    for box, low, high in own:
        if rng.random() < .5:
            solids.append(skin(box, places))
        else:                                                    # with as few triangles as a box has
            solids.append(skin(np.ones((1, 1, 1), bool), [np.array([p[a], p[b]]) for p, a, b in zip(places, low, high)]))
    return solids, skin(whole, places), places, own


def main():
    rng, start, number, told = np.random.default_rng(SEED), time.time(), 0, []
    while time.time() - start < SECONDS:
        made = body(rng)
        if made is None:
            continue
        looks = rng.normal(size=(80, 3))
        looks /= np.linalg.norm(looks, axis=1)[:, None]
        number += 1
        if ONLY and number != ONLY:
            continue
        solids, one, places, own = made
        try:
            fields = [MeshBody(MeshShape(each), bounces=1).fields(looks, [GHZ], workers=1)[:, 0, :2] for each in (np.concatenate(solids), one)]
        except Exception as error:
            told.append((number, 0., 99., 99., 99.))
            print(f'   {number}: {type(error).__name__}: {str(error)[:150]}')
            continue
        power = [np.maximum(abs(f) ** 2, 1e-12) for f in fields]
        off = 10 * np.log10(power[0] / power[1])
        told.append((number, 100 * (abs(off) <= 3).mean(), *(10 * np.log10(power[0].mean(0) / power[1].mean(0))), abs(off).max()))
        if ONLY:
            print(f'{number}: {len(solids)} solids; places in mm: ' + '; '.join(' '.join(f'{1e3 * x:.2f}' for x in p) for p in places))
            for box, low, high in own:
                print('   box from', [f'{1e3 * p[a]:.2f}' for p, a in zip(places, low)], 'to', [f'{1e3 * p[b]:.2f}' for p, b in zip(places, high)])
            print(f'   {told[-1][1]:.0f}% within 3 dB, average {told[-1][2]:+.2f} / {told[-1][3]:+.2f} dB, at most {told[-1][4]:.1f}')
            return
    told = np.array(told)
    print(f'=== {TREE.rstrip("/").rsplit("/", 1)[-1]} seed {SEED}, {GHZ:g} GHz: {len(told)} bodies, {told[:, 1].mean():.1f}% of looks within 3 dB, worst body {told[:, 1].min():.0f}%; '
          f'average level of a body off by {np.sqrt((told[:, 2:4] ** 2).mean()):.2f} dB rms, {abs(told[:, 2:4]).max():.1f} at most; bodies below 90%: {(told[:, 1] < 90).sum()}')
    for row in told[np.argsort(told[:, 1])][:8]:
        print(f'   {row[0]:4.0f}: {row[1]:3.0f}% within 3 dB, average {row[2]:+.1f} / {row[3]:+.1f} dB, at most {row[4]:.1f}')


if __name__ == '__main__':
    main()
