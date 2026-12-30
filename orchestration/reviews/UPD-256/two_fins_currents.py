"""two_fins_currents.py CHECKOUT GHZ BEVEL_DEG [per=6] [wide=MM]: the double reflection between the two beveled fins of po_codex/scripts/two_fins.py, by currents (fins.py by_currents), against GRIM before and now and against the closed form.
The closed form takes the first reflection as straight beams. The currents of the first fin radiate to the second one near field and all, so narrow bevels no longer act as mirrors of their own.
Both ways of bouncing come from the one CHECKOUT (with UPD-256). Looks: every 5 degrees between the fins, at each elevation from 0 to 40 degrees in steps of 2.5."""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
option = lambda name, usual: float(next((a.split('=')[1] for a in sys.argv if a.startswith(name + '=')), usual))
per = option('per', 6)
tree, ghz, bevel = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
source = open(os.path.join(here, '..', '..', 'cross_review', 'results', 'po_codex', 'scripts', 'two_fins.py')).read()
sys.argv = [sys.argv[0], tree, str(ghz), '0', str(bevel)]
exec(source[:source.index('az = np.arange(5.')])                          # its fins, tri, reference(look), k, lam
sys.path.insert(0, here)
from fins import by_currents                                              # noqa: E402
from ghost_backend.assembly.line_expansion import _pol_unit_vectors       # noqa: E402

split = [np.array([f[[0, i, i + 1]] for f in one for i in range(1, len(f) - 1)]) for one in fins]
across, up = np.arange(5., 85.1, 5.), np.arange(0., 40.1, 2.5)
a, b = (np.radians(x.ravel()) for x in np.meshgrid(across, up, indexing='ij'))
looks = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], 1)
v, h = _pol_unit_vectors(looks)
begun = time.time()
truth = by_currents(split[0], split[1], looks, v, h, ghz, per)
spent = time.time() - begun
closed = np.array([reference(L) for L in looks])
ways = {'closed form': closed}
both = np.concatenate(split)
for name in ('before', 'now'):
    shape = MeshShape(both)
    if name == 'before':
        shape.bounce_normals = shape.corner_normals
    two, one = (MeshBody(shape, bounces=n).fields(looks, [ghz], workers=1)[:, 0, :2] for n in (2, 1))
    ways[name] = two - one
db = lambda f: (20 * np.log10(np.maximum(abs(f), 1e-12)) + 10 * np.log10(4 * np.pi)).reshape(len(across), len(up), 2)
mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean())
x = db(truth)
print(f'{os.path.basename(tree.rstrip("/"))} {ghz:g} GHz, bevel {bevel:g} deg over {T / np.tan(np.radians(bevel)) / lam:.2f} wavelengths, fins {C / lam:.1f} wavelengths; currents in {spent:.0f} s; less the currents: mean level (share of looks within 3 dB)')
for low, high in ((0, 5), (5, 12.4), (12.4, 20), (20, 30), (30, 41)):
    some = (up >= low) & (up < high)
    print(f'  elevation {up[some][0]:4.1f} to {up[some][-1]:4.1f}, currents VV {mean(x[:, some, 0]):6.1f} dBsm: ' + '; '.join(
        f'{name} ' + ' '.join(f'{pol} {mean(db(f)[:, some, i]) - mean(x[:, some, i]):+5.1f} ({(abs(db(f) - x)[:, some, i] <= 3).mean():4.0%})' for i, pol in enumerate(('VV', 'HH'))) for name, f in ways.items()), flush=True)
