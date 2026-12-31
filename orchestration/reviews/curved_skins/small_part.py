"""small_part.py CHECKOUT sphere|cylinder RADIUS [GHZ=10] [SIDES=180] [ZETA=0] [ROLL=0] [AT=0] [ROWS=33] [old] [far] [bare] [OUT=FILE.npz]

A very small metal half sphere (0.02 wavelengths) on a metal sphere or a long metal cylinder of this radius in meters, as Assembly puts it there, against the exact answer of exact_small.py.
Its file is written as GHOST writes that of "Fastener in a flat skin", with the exact answer on a flat skin. The body is a mesh (cylinder: along y, eight radii long at each side of the part, SIDES sides),
its own response next to nothing, so the file with the parts alone counts. Told for the looks above the part's horizon, by how far above: how far VV and HH are off, for looks around the
cylinder (its plane of incidence is square to the axis), along it, and at a slant. ZETA: the skin of the body and of the file has this impedance over 377 ohm, such as 0.1+0.2j. ROLL: the part, which is round, turned by so many degrees about its axis: nothing may change.
AT: the part stands this share of a side beside the middle of a side (0.5: on a corner of the mesh). ROWS: rows of triangles along the cylinder. old: the file is written without the skin's impedance, as before
Assembly corrected anything. far: looks at every 2.5 degrees. bare: the mesh is left out."""
import inspect, os, sys, tempfile, time
import numpy as np
tree, kind, radius = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]); opt = dict(a.split('=') for a in sys.argv[4:] if '=' in a); here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [tree, tree + '/tools/GHOST', here, here + '/../UPD-264', here + '/../../cross_review/results/third_round/scripts']; sys.dont_write_bytecode = True
from exact import half_sphere
from exact_small import flat, small_part, unit
from ghost_backend.assembly.fields import save_fastener_grim
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.datasets.grid import RcsGrid
import assembly_lab as lab
ghz, sides = float(opt.get('GHZ', 10)), int(opt.get('SIDES', 180)); wave = .299792458 / ghz; k0 = 2 * np.pi / wave; small = .02 * wave; zeta = complex(opt.get('ZETA', 0)); aside = float(opt.get('AT', 0)); roll = np.radians(float(opt.get('ROLL', 0))); rows = int(opt.get('ROWS', 33)); folder = tempfile.mkdtemp(prefix='small_part_'); at = lambda name: os.path.join(folder, name); start = time.time()


def closed(line, n):
    """The surface that this outline (radius, height), from the top to the bottom, makes around z, half a side turned so that a face and not a corner lies at +x."""
    l = np.array(line, float); w = 2 * np.pi * (np.arange(n) + .5) / n; p = np.stack([l[:, None, 0] * np.cos(w), l[:, None, 0] * np.sin(w), np.repeat(l[:, 1:], n, 1)], -1); q = np.roll(p, -1, 1)
    t = np.concatenate([np.stack([p[:-1], p[1:], q[1:]], 2).reshape(-1, 3, 3), np.stack([p[:-1], q[1:], q[:-1]], 2).reshape(-1, 3, 3)]); return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]


if kind == 'sphere': a = np.linspace(0, np.pi, sides // 2 + 2 - sides // 2 % 2); line = np.c_[radius * np.sin(a), radius * np.cos(a)]; line[[0, -1], 0] = 0.
else: z = np.linspace(8, -8, rows + 1) * radius; line = np.r_[[[0., 8 * radius]], np.c_[np.full(rows + 1, radius), z], [[0., -8 * radius]]]
mesh = closed(line, sides); c, s_ = np.cos(2 * np.pi * aside / sides), np.sin(2 * np.pi * aside / sides); mesh = (mesh @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1.]]))[:, :, [1, 2, 0]]          # its axis along y, turned by the share of a side
face = np.array([radius, 0., 0.])
hit = [t for t in mesh if (t[:, 0] > 0).all() and np.sign(np.cross(t[1] - t[0], t[2] - t[0]) @ [1, 0, 0]) != 0 and all(np.cross(t[(i + 1) % 3] - t[i], face - t[i]) @ np.cross(t[1] - t[0], t[2] - t[0]) >= -1e-15 for i in range(3))]
assert hit, 'no triangle at the place of the part'; own = np.cross(hit[0][1] - hit[0][0], hit[0][2] - hit[0][0]); face = face * (hit[0][0] @ own) / (face @ own)       # on the mesh's own face
aspects = np.arange(0., 90.1, 1.); vv, hh = half_sphere(small, [], ghz, aspects)[:2]
if zeta: H, E_n, H_way = flat(np.radians(aspects), zeta); vv, hh = (np.asarray(f, complex) * (k0 * small) ** 3 / k0 for f in (E_n ** 2 / 2 + H ** 2 / 4, H_way ** 2 / 4))
takes = 'skin_impedances' in inspect.signature(save_fastener_grim).parameters and 'old' not in sys.argv          # since Assembly corrects for the curve
save_fastener_grim({ghz: dict(theta_deg=aspects, amp_vv=vv, amp_hh=hh)}, at('part.grim'), **(dict(skin_impedances={ghz: [[zeta, zeta]] * 10}) if takes else {}))
step = 2.5 if 'far' in sys.argv else 5.; az, el = np.arange(-110., 110.1, step), np.arange(-85., 85.1, step); lab.body(at('body.grim'), az, el, [ghz], 1e-12); lab.stl(at('body.stl'), mesh)
with open(at('points.csv'), 'w') as f: f.write(f'x,y,z,roll_x,roll_y,roll_z\n{float(face[0])!r},0,0,0,{float(np.sin(roll))!r},{float(np.cos(roll))!r}\n')
vehicle = Vehicle(at('body.grim'), *([] if 'bare' in sys.argv else [at('body.stl')]), units='meters'); said = vehicle.add_3d_part(at('part.grim'), at('points.csv')); built = vehicle.build(at('total.grim'))
grid = RcsGrid.load(str(built.features_only_output_path)); order = [list(map(str, grid.polarizations)).index(p) for p in ('VV', 'HH', 'VH')]; got = np.asarray(grid.rcs)[:, :, 0][:, :, order] / np.sqrt(4 * np.pi)
if kind == 'cylinder': keep = [i for i, x in enumerate(az) if abs(abs(x) - 90) > 1e-9]; az, got = az[keep], got[keep]          # exactly along an endless cylinder there is no answer
A, E = np.meshgrid(np.radians(az), np.radians(el), indexing='ij'); look = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1).reshape(-1, 3); v, h = _pol_unit_vectors(look)
right = small_part(kind, k0 * radius, look, v, h, [1., 0, 0], axis=[0, 1., 0], zeta=zeta) * (k0 * small) ** 3 / k0 * np.exp(2j * k0 * look @ face)[:, None]; level = lambda x: 20 * np.log10(np.abs(x) + 1e-30) + 10 * np.log10(4 * np.pi)
got = got.reshape(-1, 3); above = np.degrees(np.arcsin(np.clip(look[:, 0], -1, 1))); off = level(got) - level(right); turn = np.degrees(np.angle(got / right)); slant = np.degrees(np.arctan2(np.abs(look[:, 2]), np.abs(look[:, 1])))      # 90: around the cylinder, 0: along it
print(f'{os.path.basename(tree)}: {kind}, radius {radius:g} m, {ghz:g} GHz, k a {k0 * radius:.0f}; {len(mesh)} triangles; Assembly says: {said}; {time.time() - start:.0f} s')
near = above > 75; print(f'   straight on: VV {np.median(off[near, 0]):+.2f} dB, HH {np.median(off[near, 1]):+.2f} dB, phase {np.median(turn[near, 0]):+.1f} and {np.median(turn[near, 1]):+.1f} degrees')
# The two ends of the tab's polarizations: E in the plane of incidence, or square to it. Both together: the 2 x 2 matrix, by its largest and smallest singular value.
def two(f): m = np.empty((len(f), 2, 2), complex); m[:, 0, 0], m[:, 1, 1], m[:, 0, 1], m[:, 1, 0] = f[:, 0], f[:, 1], f[:, 2], f[:, 2]; return m
way = unit(look - look[:, :1] * [1., 0, 0] + [0, 0, 1e-12]); across = np.cross([1., 0, 0], way); inside = np.cross(look, across); turned = np.stack([np.stack([(inside * v).sum(1), (inside * h).sum(1)], 1), np.stack([(across * v).sum(1), (across * h).sum(1)], 1)], 1)
own_got, own_right = (np.einsum('npi,nij,nqj->npq', turned, two(f), turned) for f in (got, right)); names = ('E in the plane of incidence', 'E square to it')
for title, use in ([('all looks', slice(None))] if kind == 'sphere' else [('around the cylinder', slant > 80), ('at a slant, 30 to 60 degrees', (slant >= 30) & (slant <= 60)), ('along it', slant < 10)]):
    pick = np.zeros(len(look), bool); pick[use] = True; print(f'   {title}: dB off (Assembly less exact), median and worst, and the phase, by how far the radar is above the part\'s horizon')
    for p, name in enumerate(names):
        d, w = level(own_got[:, p, p]) - level(own_right[:, p, p]), np.degrees(np.angle(own_got[:, p, p] / own_right[:, p, p])); words = []
        for low, high in ((0.01, 5.1), (5.1, 10.1), (10.1, 15.1), (15.1, 20.1), (20.1, 30.1), (30.1, 60.1), (60.1, 90.1)):
            s = pick & (above > low) & (above <= high)
            if s.any(): words.append(f'{low:.0f}-{high:.0f}: {np.median(d[s]):+.1f}, {d[s][np.argmax(np.abs(d[s]))]:+.1f} ({np.median(w[s]):+.0f} deg)')
        print(f'      {name:28s} ' + '; '.join(words))
    s = pick & (above > .01); weak = level(own_right[s, 0, 0]); d = np.abs(np.r_[level(own_got[s, 0, 0]) - level(own_right[s, 0, 0]), level(own_got[s, 1, 1]) - level(own_right[s, 1, 1])])
    print(f'      within 3 dB: {np.mean(d[:s.sum()] < 3):.0%} and {np.mean(d[s.sum():] < 3):.0%} of {s.sum()} looks')
below, deep = above < -.01, (above < -4) & (above > -6)
print(f'   below the horizon Assembly gives at most {level(np.abs(got[below]).max()) - level(own_right[near, 0, 0]).max():.0f} dB from what comes back straight on; exact, 5 degrees below: {np.median(level(own_right[deep, 0, 0])) - level(own_right[near, 0, 0]).max():.1f} and {np.median(level(own_right[deep, 1, 1])) - level(own_right[near, 0, 0]).max():.1f} dB')
if 'OUT' in opt: np.savez(opt['OUT'], look=look, got=got, right=right, above=above, slant=slant)
