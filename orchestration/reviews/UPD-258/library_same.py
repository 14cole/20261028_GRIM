"""library_same.py CHECKOUT digits SEED COUNT: the mean of exp(j phase) over single triangles from the library and from NumPy, against 80 digits (needs mpmath).
library_same.py CHECKOUT sums SEED SECONDS: random sums, library against NumPy: phases from 1e-9 to 1e8, equal corners, zeros, no triangle at all, one or many frequencies in any order, weights of every shape.
library_same.py CHECKOUT bodies SEED SECONDS: random bodies (generator of ../UPD-257/alone_or_together.py), all bounces, bare and coated, one or two workers, several frequencies: with the library and without it."""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np                                                       # noqa: E402

tree, what, seed, much = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402
from ghost_backend.twod.assembly.native import phase                      # noqa: E402

assert phase.available(), 'the library is not available'
name = os.path.basename(tree.rstrip('/\\'))
rng = np.random.default_rng(seed)


def corners_of(count, rng):
    """Phases at the three corners: any size, any difference, and some of them equal or zero."""
    base = rng.uniform(-1, 1, count) * 10. ** rng.uniform(-3, 7.7, count)
    apart = rng.normal(size=(2, count)) * 10. ** rng.uniform(-9, 4, count)
    p = np.stack([base, base + apart[0], base + apart[1]])
    near = rng.random(count) < .2                                        # around the limit at 1e-3
    p[1:, near] = p[0, near] + 1e-3 * rng.uniform(-1.05, 1.05, (2, near.sum()))
    for i, j in ((0, 1), (0, 2), (1, 2)):
        same = rng.random(count) < .03
        p[i, same] = p[j, same]
    same = rng.random(count) < .03
    p[:, same] = p[0, same]
    p[:, rng.random(count) < .02] = 0.
    return p[rng.permutation(3)]


if what == 'digits':
    import mpmath as mp
    mp.mp.dps = 80
    p = corners_of(int(much), rng)
    k = np.ones(1)
    library = np.array([phase.sums(p[:, i:i + 1], k, np.ones((1, 1), complex))[0] for i in range(p.shape[1])])
    with np.errstate(all='ignore'):
        numpy = m._phase_integral(*p)

    def exact(a, b, c):
        a, b, c = mp.mpf(a), mp.mpf(b) + mp.mpf(10) ** -30, mp.mpf(c) - mp.mpf(10) ** -30
        e = lambda x: mp.expj(x)
        return complex(-2 * ((e(a) - e(b)) / (a - b) - (e(b) - e(c)) / (b - c)) / (a - c))
    right = np.array([exact(*p[:, i]) for i in range(p.shape[1])])
    size = abs(p).max(axis=0)
    for low, high in ((0, 1e2), (1e2, 1e4), (1e4, 1e6), (1e6, 1e8)):
        on = (size >= low) & (size < high)
        print(f'{name}, phases {low:g} to {high:g}: {on.sum()} triangles; largest error library {abs(library - right)[on].max():.1e}, NumPy {abs(numpy - right)[on].max():.1e}')
elif what == 'sums':
    begun, done, worst, bad = time.time(), 0, 0., 0
    while time.time() - begun < much:
        count, frequencies = int(rng.choice([0, 1, 2, 127, 128, 129, 300, 2000])), int(rng.integers(1, 9))
        p = corners_of(count, rng) if count else np.zeros((3, 0))
        k = 10. ** rng.uniform(-2, 0, frequencies) * rng.choice([1, 1, 1, 0], frequencies)
        shape = [(), (2,), (2, 2), (3,)][rng.integers(4)]
        wide = frequencies if rng.random() < .5 else 1
        weight = rng.normal(size=(count, wide, *shape)) + (0 if rng.random() < .3 else 1j) * rng.normal(size=(count, wide, *shape))
        order = first = last = None
        if rng.random() < .6:
            order = np.argsort(k, kind='stable')
            first = rng.integers(0, frequencies + 1, count)
            last = np.minimum(first + rng.integers(0, frequencies + 1, count), frequencies)
        phase.ENABLED = True
        a = m._phase_sums(p, k, weight, None, order, first, last)
        phase.ENABLED = False
        with np.errstate(all='ignore'):
            b = m._phase_sums(p, k, weight, None, order, first, last)
        phase.ENABLED = True
        assert a.shape == b.shape == (frequencies, *shape), (a.shape, b.shape)
        # Each phase itself is only known to its rounding.
        scale = (abs(weight).max(axis=tuple(range(1, weight.ndim)), initial=0.) * (1e-9 + 4e-16 * abs(p).max(axis=0, initial=0.))).sum() + 1e-300
        off = abs(a - b).max(initial=0.)
        worst, bad, done = max(worst, off / scale), bad + (off > scale), done + 1
    print(f'{name}, seed {seed}: {done} random sums, library against NumPy: {bad} further apart than 1e-9 of each triangle; the most is {worst:.2f} of that')
else:
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-257', 'alone_or_together.py')).read()
    exec(text[text.index('def turned('):text.index("if sys.argv[1] == 'same':")])
    begun, done, worst, times, db = time.time(), 0, 0., np.zeros(2), 0.
    while time.time() - begun < much:
        rng = np.random.default_rng([seed, done])
        kind, t, part = body(rng)
        f = rng.uniform(3., 11., int(rng.choice([1, 2, 5, 12, 40]))) * .2998 / np.ptp(t.reshape(-1, 3), axis=0).max()
        coated = rng.random() < .4
        skin = rng.integers(0, 3, part.max() + 1)[part] if coated else None
        Z = rng.uniform(0., 1.5, (2, len(f))) + 1j * rng.uniform(-1., 1., (2, len(f))) if coated else None
        v = rng.normal(size=(3, 3))
        looks = v / np.linalg.norm(v, axis=1)[:, None]
        b = m.MeshBody(m.MeshShape(t, skin=skin) if coated else m.MeshShape(t), bounces=[None, 1, 3][rng.integers(3)])
        found = []
        for number, on in enumerate((True, False)):
            phase.ENABLED = on
            t0 = time.process_time()
            found.append(b.fields(looks, f, impedance=Z, workers=1))
            times[number] += time.process_time() - t0
        phase.ENABLED = True
        a, n = found
        worst = max(worst, (abs(a - n) / abs(n).max()).max())
        level = lambda x: 10 * np.log10(abs(x) ** 2 + 1e-300)
        near = level(n) > level(n).max() - 100
        db = max(db, abs(level(a) - level(n))[near].max())
        done += 1
    print(f'{name}, seed {seed}: {done} bodies with and without the library: at most {worst:.1e} of the peak apart, {db:.1e} dB down to 100 dB below it; {times[1]:.1f} -> {times[0]:.1f} CPU s')
