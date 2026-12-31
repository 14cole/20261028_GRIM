"""same_ways.py CHECKOUT [GHZ=10] [other]: does the correction for a curved skin give the same however the same vehicle is described?

A half sphere of 0.1 wavelengths, saved as GHOST's run "Fastener in a flat skin" saves it, on a metal tube with an ogive nose (radius 76 mm, axis along y, nose at +y). Each line compares two builds:
the largest difference in dB of VV and HH at all looks within 30 dB of the strongest. other: the same file without the mark of that run, so that nothing is corrected (what the way itself costs)."""
import inspect, os, sys, tempfile
import numpy as np
tree = os.path.abspath(sys.argv[1]); opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a); here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [tree, tree + '/tools/GHOST', here + '/../UPD-264', here + '/../../cross_review/results/third_round/scripts']; sys.dont_write_bytecode = True
from exact import half_sphere
from ghost_backend.assembly.fields import save_fastener_grim
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.datasets.grid import RcsGrid
import assembly_lab as lab
ghz = float(opt.get('GHZ', 10)); wave = .299792458 / ghz; folder = tempfile.mkdtemp(prefix='same_ways_'); at = lambda n: os.path.join(folder, n); count = [0]; aspects = np.arange(0., 90.1, 1.)
takes = 'skin_impedances' in inspect.signature(save_fastener_grim).parameters and 'other' not in sys.argv


def part(name, f, radius):
    vv, hh = half_sphere(radius, [], f, aspects)[:2]
    save_fastener_grim({f: dict(theta_deg=aspects, amp_vv=vv, amp_hh=hh)}, at(name), **(dict(skin_impedances={f: [[0, 0]] * 10}) if takes else {})); return at(name)


def tube(sides=180, turn=0., scale=1., ends=True, rows=.02):
    """Triangles, facing out: an ogive 0.2 long on a tube 0.4 long, radius 0.076."""
    R, long = .076 * scale, .2 * scale; big = (R ** 2 + long ** 2) / (2 * R); z = np.linspace(long, 0, 25); r = np.sqrt(big ** 2 - z ** 2) - (big - R); r[0] = 0.; n = int(round(.4 / rows)); l = [*zip(r, z), *[(R, -.4 * scale * i / n) for i in range(1, n + 1)]]; l = np.array(l + [(0, -.4 * scale)] if ends else l[1:])
    w = np.radians(turn) + 2 * np.pi * (np.arange(sides) + .5) / sides; p = np.stack([l[:, None, 0] * np.sin(w), np.repeat(l[:, 1:], sides, 1), l[:, None, 0] * np.cos(w)], -1); q = np.roll(p, -1, 1)
    m = np.concatenate([np.stack([p[:-1], p[1:], q[1:]], 2).reshape(-1, 3, 3), np.stack([p[:-1], q[1:], q[:-1]], 2).reshape(-1, 3, 3)]); return m[np.linalg.norm(np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]), axis=1) > 1e-14]


def place(turn, y, scale=1.): t = np.radians(turn); return np.array([.076 * scale * np.sin(t), y * scale, .076 * scale * np.cos(t)]), np.array([np.sin(t), 0, np.cos(t)])
def csv(name, points, columns='x,y,z', extra=()):
    with open(at(name), 'w') as f: f.write(columns + '\n' + ''.join(','.join(repr(float(x)) for x in [*p, *(extra[i] if len(extra) else [])]) + '\n' for i, p in enumerate(points)))
    return at(name)


AZ, EL = np.arange(0., 360., 5.), np.arange(-75., 75.1, 7.5)
def build(mesh, points, f=ghz, radius=.1 * wave, az=AZ, el=EL, unit='meters', save=False, vehicle=None, features=True, **more):
    """The features alone, (azimuth, elevation, [VV HH VH]). points: a CSV."""
    count[0] += 1; n = count[0]; lab.body(at(f'body{n}.grim'), az, el, [f], 1e-12); lab.stl(at(f'body{n}.stl'), mesh); flip = more.pop('flip_normals', False); shadow = more.pop('shadow', True)
    v = Vehicle(at(f'body{n}.grim'), at(f'body{n}.stl'), units=unit, flip_normals=flip, shadow=shadow); v.add_3d_part(part(f'part{n}.grim', f, radius), points, onto_surface=True, **more)
    if save: from GRIM_Backend.assembly import recipe; v.save(at(f'vehicle{n}.asy')); more['saved'] = at(f'vehicle{n}.asy')
    b = v.build(at(f'total{n}.grim')); g = RcsGrid.load(str(b.features_only_output_path)); order = [list(map(str, g.polarizations)).index(p) for p in ('VV', 'HH', 'VH')]; return np.asarray(g.rcs)[:, :, 0][:, :, order], b


def told(title, a, b, sign=1):
    la, lb = (20 * np.log10(np.abs(x[..., :2]) + 1e-30) for x in (a, b)); strong = np.maximum(la, lb) > la.max() - 30; dark = strong & (np.minimum(la, lb) < -300); strong &= ~dark; more = f', {int(dark.sum())} more in only one of them' if dark.any() else ''; phase = np.abs(np.angle(a[..., :2] * np.conj(b[..., :2])))[strong]
    print(f'   {title:78s} {np.abs(la - lb)[strong].max():9.2g} dB, phase {np.degrees(phase.max()):8.2g} degrees, of {int(strong.sum())} levels{more}')


mesh = tube(); here_, _ = place(33., -.12); one = csv('one.csv', [here_]); base, built = build(mesh, one)
print(f'{os.path.basename(tree)}: tube with an ogive nose, {ghz:g} GHz, {len(mesh)} triangles, {"corrected" if takes else "not corrected"}; strongest {20 * np.log10(np.abs(base[..., :2]).max()):.1f} dBsm')
told('the same again', base, build(mesh, one)[0])
for angle in (10., 33., 90.): told(f'the part turned by {angle:g} degrees in its CSV (it is round)', base, build(mesh, csv('angle.csv', [here_], 'x,y,z,angle', [[angle]]))[0])
told('the mesh turned by 40 degrees about the axis, part and radar left alone', base, build(tube(turn=40.), one)[0])
told('the mesh turned by 0.7 degrees (the part on another place of its facet)', base, build(tube(turn=.7), one)[0])
moved = np.cross([0, 1., 0], [0, 0, 0]); shift = np.array([.3, -.2, .15]); far = build(mesh + shift, csv('far.csv', [here_ + shift]))[0]; A, E = np.meshgrid(np.radians(AZ), np.radians(EL), indexing='ij'); look = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1)
told('the vehicle moved by 0.3, -0.2, 0.15 m, less the phase of the way', base, far * np.exp(-2j * 2 * np.pi / wave * look @ shift)[..., None])
turned = build(tube(turn=0.) @ np.array([[0, 1., 0], [-1, 0, 0], [0, 0, 1]]).T @ np.eye(3), csv('quarter.csv', [np.array([[0, 1., 0], [-1, 0, 0], [0, 0, 1]]) @ here_]))[0]; told('the vehicle turned by 90 degrees about z, with the radar', base, np.roll(turned, 18, 0))
mirrored = build(mesh, one, mirror='x')[0]; both = build(mesh, csv('both.csv', [here_, here_ * [-1, 1, 1]]))[0]; told('mirrored by Assembly / both points in the CSV', mirrored, both)
flipped = mirrored[(18 * 2 - np.arange(len(AZ))) % len(AZ)]; told('the mirrored pair seen from the mirrored side', mirrored, flipped)
other_ = csv('other.csv', [place(-60., -.25)[0]]); told('two copies together / the sum of two builds', build(mesh, csv('two.csv', [here_, place(-60., -.25)[0]]))[0], base + build(mesh, other_)[0])
told('a CSV and a mesh in inches', base, build(mesh / .0254, csv('inch.csv', [here_ / .0254]), unit='inches')[0])
told('twice as large at half the frequency (levels less 6 dB)', base, build(tube(scale=2.), csv('large.csv', [2 * here_]), f=ghz / 2, radius=.2 * wave)[0] / 2)
told('in a folder of the parts list', base, build(mesh, one, folder='Panel 1')[0])
told('without the shadow of the body', base, build(mesh, one, shadow=False)[0])
open_ = tube(ends=False); told('an open mesh without the rear end', base, build(open_, one)[0]); told('the same with its triangles inside out and Flip normals', build(open_, one)[0], build(open_[:, ::-1], one, flip_normals=True)[0])
for sides in (24, 48, 90): told(f'a coarser mesh, {sides} sides', base, build(tube(sides), one)[0])
told('long triangles (rows of 0.2 m)', base, build(tube(rows=.2), one)[0]); told('short triangles (rows of 5 mm)', base, build(tube(rows=.005), one)[0])
noisy = np.random.default_rng(3); m = tube(72); corners, back = np.unique(np.round(m.reshape(-1, 3), 9), axis=0, return_inverse=True); axis = np.hypot(corners[:, 0], corners[:, 2]); slide = noisy.uniform(-.004, .004, len(corners)) * ((corners[:, 1] < -.01) & (corners[:, 1] > -.39)); corners[:, 1] += slide; told('an uneven mesh of 72 sides, corners slid along the tube', build(tube(72), one)[0], build(corners[back.reshape(-1)].reshape(-1, 3, 3), one)[0])


def by_outline(points, **more):
    """The same tube as a body from GHOST, which brings its outline along: no mesh."""
    from ghost_backend.assembly.fields import save_monostatic_grim
    big = (.076 ** 2 + .2 ** 2) / (2 * .076); z = np.linspace(.2, 0, 201); r = np.sqrt(big ** 2 - z ** 2) - (big - .076); r[0] = 0.; line = np.array([*zip(r, z), (.076, -.4), (0., -.4)]); aspect = np.degrees(np.arccos(np.clip(np.cos(np.radians(EL))[:, None] * np.cos(np.radians(AZ)), -1, 1))).ravel(); looks = aspect[np.unique(np.round(aspect, 9), return_index=True)[1]]; count[0] += 1; n = count[0]
    save_monostatic_grim({ghz: dict(theta_deg=looks, amp_vv=1e-12 + 0j * looks, amp_hh=1e-12 + 0j * looks)}, line, at(f'round{n}.grim'), azimuths_deg=AZ, elevations_deg=EL, axis_az_deg=90.)
    v = Vehicle(at(f'round{n}.grim'), units='meters'); v.add_3d_part(part(f'part{n}.grim', ghz, .1 * wave), points, onto_surface=True, **more); g = RcsGrid.load(str(v.build(at(f'total{n}.grim')).features_only_output_path))
    order = [list(map(str, g.polarizations)).index(p) for p in ('VV', 'HH', 'VH')]; return np.asarray(g.rcs)[:, :, 0][:, :, order]


on_nose = csv('nose.csv', [[.076 * .6 * np.sin(np.radians(33.)), .12, .076 * .6 * np.cos(np.radians(33.))]])
told('the outline of a body from GHOST in place of the mesh', base, by_outline(one)); told('the same, the part on the nose', build(mesh, on_nose)[0], by_outline(on_nose)); told('the same, a finer mesh of 720 sides', build(tube(720, rows=.005), on_nose)[0], by_outline(on_nose))
