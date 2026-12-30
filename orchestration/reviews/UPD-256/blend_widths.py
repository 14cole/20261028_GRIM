"""blend_widths.py CHECKOUT example FULLWAVE.npz [FULLWAVE.npz ...] | CHECKOUT random SEED SECONDS [size=3,8]
What if the direction of a bounce is blended over a part of a flat face beside its crease, instead of over the whole triangle ("before") or not at all ("now")?
main's way blends over one triangle on each side of a crease. With every triangle cut in four once, twice or three times it blends over a half, a quarter or an eighth of the width of the triangles as drawn.
So this tells whether a blend over a fixed share of the face would come closer to the better references, whatever the mesh.
example: two fins of the example rocket against full wave, from what example_fins_rwg.py has stored. random: pairs of fins against currents that radiate from one fin to the other, as in fins_by_currents.py."""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
tree, what = sys.argv[1:3]
sys.path[:0] = [tree, tree + '/tools/GHOST', here]
from fins import beveled_fin, by_currents, closed                         # noqa: E402
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402
from ghost_backend.assembly.fields import radar_frame_basis               # noqa: E402
from ghost_backend.assembly.line_expansion import _pol_unit_vectors       # noqa: E402

WAYS = [('no blend', 0, False), ('over the triangle', 0, True), ('over 1/2', 1, True), ('over 1/4', 2, True), ('over 1/8', 3, True)]


def cut(t, times):
    for _ in range(times):
        a, b, c = t.transpose(1, 0, 2)
        d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(p, axis=1) for p in ((a, d, f), (b, e, d), (c, f, e), (d, e, f))])
    return t


def bounced(t, times, blended, looks, ghz, bounces):
    shape = m.MeshShape(cut(t, times))
    if blended:
        shape.bounce_normals = shape.corner_normals
    return m.MeshBody(shape, bounces=bounces).fields(looks, [ghz], workers=1)[:, 0]


mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean())
if what == 'example':
    t, block, names = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')
    t = t[block == names.index('fins')] * .0254
    t = closed(t[t.mean(axis=1)[:, 0] > 0])
    total = {name: [] for name, *_ in WAYS}
    for path in sys.argv[3:]:
        data = np.load(path)
        off, exact, ghz, elevations = data['off'], data['exact'], float(data['ghz']), data['elevations']
        look, basis = radar_frame_basis(90. - off, elevations, 90)
        print(f'{ghz:g} GHz, PO less full wave: mean level (share of looks within 3 dB)')
        for name, times, blended in WAYS:
            f = bounced(m.to_axis_frame(t), times, blended, look, ghz, None)
            jones = np.einsum('nai,nab,nbj->nij', basis, f[:, [0, 2, 2, 1]].reshape(-1, 2, 2), basis).reshape(len(off), len(elevations), 4)[..., [0, 3]]
            x = 10 * np.log10(4 * np.pi * abs(jones) ** 2 + 1e-30)
            line = []
            for low, high in ((0, 85), (85, 95), (95, 115), (115, 130), (0, 130), (0, 181)):
                some = (off >= low) & (off < high)
                line.append(f'{low}-{high}: ' + ' '.join(f'{pol} {mean(x[some][..., p]) - mean(exact[some][..., p]):+5.1f} ({(abs(x - exact)[some][..., p] <= 3).mean():4.0%})' for p, pol in enumerate(('VV', 'HH'))))
            near = exact > exact.max(axis=(0, 1)) - 30
            total[name].append([(abs(x - exact)[off < 130] <= 3).mean(), (abs(x - exact) <= 3).mean(), (abs(x - exact)[near] <= 3).mean()])
            print(f'  {name:18s} ' + '; '.join(line), flush=True)
    print('all of them, looks within 3 dB: up to 130 degrees off the nose, all looks, looks within 30 dB of the peak')
    for name, rows in total.items():
        print(f'  {name:18s} ' + ' '.join(f'{x:4.0%}' for x in np.mean(rows, axis=0)))
    sys.exit()

seed, much = int(sys.argv[3]), float(sys.argv[4])
low, high = (float(x) for x in next((a.split('=')[1] for a in sys.argv if a.startswith('size=')), '3,8').split(','))
begun, number, rows = time.time(), 0, []
while time.time() - begun < much:
    rng = np.random.default_rng([seed, number])
    number += 1
    ghz = 3.
    lam = .299792458 / ghz
    chord, span = np.exp(rng.uniform(np.log(low), np.log(high), 2)) * lam
    if not .4 < chord / span < 2.5:
        continue
    bevel = rng.uniform(1.5, 9.5)
    wide = rng.uniform(.1, .4) * chord
    half = wide * np.tan(np.radians(bevel))
    if half > .25 * lam:
        continue
    front, rear = rng.uniform(0., .25, 2) * chord * (rng.random(2) < .6)
    if chord - front - rear < 2.2 * wide:
        continue
    inner = rng.uniform(.2, 1.) * lam
    one = beveled_fin(chord, span, half, bevel, inner, front, rear)
    one[:, :, 2] -= chord / 2
    other = one[:, ::-1][:, :, [1, 0, 2]]
    a, b = (np.radians(g.ravel()) for g in np.meshgrid(np.arange(15., 76., 15.), np.arange(-40., 41., 4.), indexing='ij'))
    looks = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], 1)
    v, h = _pol_unit_vectors(looks)
    db = lambda f: 20 * np.log10(np.maximum(abs(f), 1e-12)) + 10 * np.log10(4 * np.pi)
    x = db(by_currents(one, other, looks, v, h, ghz, 5))
    near, both, row = x > x.max(axis=0) - 30, np.concatenate([one, other]), []
    for name, times, blended in WAYS:
        y = db(bounced(both, times, blended, looks, ghz, 2)[:, :2] - bounced(both, times, blended, looks, ghz, 1)[:, :2])
        row += [(abs(y - x)[near] <= 3).mean(), np.median(abs(y - x)[near]), np.mean([mean(y[:, i]) - mean(x[:, i]) for i in (0, 1)])]
    rows.append(row)
    print(f'  {number - 1:4d}: chord {chord / lam:4.1f}, span {span / lam:4.1f}, bevel {bevel:3.1f} deg | double reflection within 3 dB: ' + ', '.join(f'{name} {row[3 * i]:4.0%}' for i, (name, *_) in enumerate(WAYS)), flush=True)
r = np.array(rows)
print(f'{os.path.basename(tree.rstrip("/"))}, seed {seed}: {len(r)} pairs of fins')
for i, (name, *_) in enumerate(WAYS):
    print(f'  {name:18s} within 3 dB {r[:, 3 * i].mean():.0%}, median off {r[:, 3 * i + 1].mean():.2f} dB, mean level {r[:, 3 * i + 2].mean():+.2f} dB, its size {abs(r[:, 3 * i + 2]).mean():.2f} dB')
