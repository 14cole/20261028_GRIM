"""near_ends.py CHECKOUT BODY [GHZ=10] [SIDES=180] [ZETA=0] [ROLL=0] [EXACT=FOLDER] [old] [nose]

A very small metal half sphere (0.02 wavelengths) on the skin of a metal round body, as Assembly puts it there, against the exact answer of exact_round.py. The bodies stand upright, sizes in meters:
  tube:RADIUS       a tube 0.36 long with flat ends, the part 0.25, 0.5, 1, 2 and 6 wavelengths below its upper edge
  end:RADIUS        the same tube, the part on its upper flat end: beside its middle, halfway and three quarters of the way to the edge; "up" is toward the middle there, "down" toward the edge beside it
  cone:RADIUS:DEG   a cone of this half angle on a tube 0.2 long; the part at a quarter, half and three quarters of the cone, half a wavelength above the bend, and 0.5, 1, 2 and 4 wavelengths below it, as far as the tube goes
  ogive:RADIUS:LENGTH  an ogive on a tube 0.2 long; the part at a quarter, half and three quarters of the ogive, and two wavelengths behind it
  round:RADIUS      half a sphere on a tube 0.2 long; the part in the middle of this nose (0.05 wavelengths beside it), 30 and 60 degrees from there
Told for the looks above the part's own horizon: the share within 3 dB for E in the plane of incidence and for E square to it, all together and in the lowest 20 degrees by the side the radar is on (toward
the upper end, around the body, toward the lower end; medians in dB, Assembly less exact). EXACT keeps the exact answers. old: the part's file without the skin's impedance (nothing is corrected).
ZETA: the skin of the body and of the file has this impedance over 377 ohm, such as 0.1+0.2j.
ROLL: the part, which is round, turned by so many degrees about its axis: nothing may change.
nose: only looks within 20 degrees of the upper end, from 0.5 degrees on, told by the look's angle off that end, for the VV and HH of a body that lies level."""
import inspect, os, sys, tempfile, time
import numpy as np
tree, name = os.path.abspath(sys.argv[1]), sys.argv[2]; opt = dict(a.split('=') for a in sys.argv[3:] if '=' in a); here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [tree, tree + '/tools/GHOST', here, here + '/../UPD-264', here + '/../../cross_review/results/third_round/scripts']; sys.dont_write_bytecode = True
from exact import half_sphere
from exact_small import flat
from exact_round import currents, panels, small_part
from ghost_backend.assembly.fields import save_fastener_grim
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.datasets.grid import RcsGrid
import assembly_lab as lab
ghz, sides, zeta = float(opt.get('GHZ', 10)), int(opt.get('SIDES', 180)), complex(opt.get('ZETA', 0)); roll = np.radians(float(opt.get('ROLL', 0))); wave = .299792458 / ghz; k0 = 2 * np.pi / wave; small = .02 * wave; folder = tempfile.mkdtemp(prefix='near_ends_'); at = lambda n: os.path.join(folder, n); start = time.time()
kind, *sizes = name.split(':'); sizes = [float(x) for x in sizes]; radius = sizes[0]
if kind == 'tube':
    corners = [(0, .18), (radius, .18), (radius, -.18), (0, -.18)]; places = [(f'{d:g} wavelengths below the edge', (radius, .18 - d * wave), (1., 0.)) for d in (.25, .5, 1, 2, 6)]
elif kind == 'end':
    corners = [(0, .18), (radius, .18), (radius, -.18), (0, -.18)]; places = [(f'{r * 1e3:.1f} mm from the middle of the end, {(radius - r) / wave:.2f} wavelengths from its edge', (r, .18), (0., 1.)) for r in (.1 * wave, .5 * radius, .75 * radius)]
elif kind == 'cone':
    lean = np.radians(sizes[1]); long = radius / np.tan(lean); corners = [(0, long), (radius, 0), (radius, -.2), (0, -.2)]; out = (np.cos(lean), np.sin(lean))
    places = [(f'{f:g} of the cone from its tip', (radius * f, long * (1 - f)), out) for f in (.25, .5, .75)] + [('half a wavelength before the bend', (radius - .5 * wave * np.sin(lean), .5 * wave * np.cos(lean)), out), *((f'{d:g} wavelengths behind the bend', (radius, -d * wave), (1., 0.)) for d in (.5, 1, 2, 4) if d * wave < .19)]
elif kind == 'round':
    t = np.linspace(0, np.pi / 2, 61); corners = [(0., radius), *zip(radius * np.sin(t[1:]), radius * np.cos(t[1:])), (radius, -.2), (0, -.2)]
    places = [(told, (radius * np.sin(a), radius * np.cos(a)), (np.sin(a), np.cos(a))) for told, a in (('in the middle of the round nose', .05 * wave / radius), ('30 degrees from its middle', np.pi / 6), ('60 degrees from its middle', np.pi / 3))]
else:
    long = sizes[1]; big = (radius ** 2 + long ** 2) / (2 * radius); z = np.linspace(long, 0, 61); r = np.sqrt(big ** 2 - z ** 2) - (big - radius); r[0] = 0.; corners = [*zip(r, z), (radius, -.2), (0, -.2)]
    places = [(f'{f:g} of the ogive from its tip', (np.sqrt(big ** 2 - (long * (1 - f)) ** 2) - (big - radius), long * (1 - f)), (np.sqrt(1 - (long * (1 - f) / big) ** 2), long * (1 - f) / big)) for f in (.25, .5, .75)] + [('two wavelengths behind the ogive', (radius, -2 * wave), (1., 0.))] * (2 * wave < .19)
nose = 'nose' in sys.argv; thetas, turns = (np.array([.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 18, 20]), np.arange(0., 91., 5.)) if nose else (np.arange(5., 176., 5.), np.arange(0., 111., 5.)); kept = os.path.join(opt['EXACT'], f'{name.replace(":", "_")}_{ghz:g}{"_nose" if nose else ""}{"_" + opt["ZETA"] if zeta else ""}.npz') if 'EXACT' in opt else None
if kept and os.path.exists(kept): right = np.load(kept)['right']
else:
    line = panels(corners, wave, fine=[p for _, p, _ in places]); fields, _ = currents(line, ghz, thetas, [p for _, p, _ in places], np.radians(-turns), zeta); right = small_part(fields) * (k0 * small) ** 3 / k0          # (place, theta, turn, VV HH VH)
    if kept: np.savez_compressed(kept, right=right)
told = time.time() - start
# The mesh, a face at +x at every height, with a ring of corners at least every 0.02.
rings = [np.array(corners[0], float)]
for a, b in zip(np.array(corners[:-1], float), np.array(corners[1:], float)): n = max(1, int(np.ceil(np.linalg.norm(b - a) / .02))) if a[0] and b[0] else max(1, int(np.ceil(np.linalg.norm(b - a) / .01))); rings += [a + (b - a) * i / n for i in range(1, n + 1)]
l = np.array(rings); w = 2 * np.pi * (np.arange(sides) + .5) / sides; p = np.stack([l[:, None, 0] * np.cos(w), l[:, None, 0] * np.sin(w), np.repeat(l[:, 1:], sides, 1)], -1); q = np.roll(p, -1, 1)
mesh = np.concatenate([np.stack([p[:-1], p[1:], q[1:]], 2).reshape(-1, 3, 3), np.stack([p[:-1], q[1:], q[:-1]], 2).reshape(-1, 3, 3)]); mesh = mesh[np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1) > 1e-14]
aspects = np.arange(0., 90.1, 1.); vv, hh = half_sphere(small, [], ghz, aspects)[:2]; skin = flat(np.radians(aspects), zeta); vv, hh = ((skin[1] ** 2 / 2 + skin[0] ** 2 / 4) * (k0 * small) ** 3 / k0, skin[2] ** 2 / 4 * (k0 * small) ** 3 / k0) if zeta else (vv, hh); takes = 'skin_impedances' in inspect.signature(save_fastener_grim).parameters and 'old' not in sys.argv
save_fastener_grim({ghz: dict(theta_deg=aspects, amp_vv=vv, amp_hh=hh)}, at('part.grim'), **(dict(skin_impedances={ghz: [[zeta, zeta]] * 10}) if takes else {}))
lab.body(at('body.grim'), turns, (90. - thetas)[::-1], [ghz], 1e-12); lab.stl(at('body.stl'), mesh)
A, T = np.meshgrid(np.radians(turns), np.radians(thetas), indexing='ij'); look = np.stack([np.sin(T) * np.cos(A), np.sin(T) * np.sin(A), np.cos(T)], -1).reshape(-1, 3); v, h = _pol_unit_vectors(look)
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True); level = lambda x: 20 * np.log10(np.abs(x) + 1e-30) + 10 * np.log10(4 * np.pi)
def two(f): m = np.empty((len(f), 2, 2), complex); m[:, 0, 0], m[:, 1, 1], m[:, 0, 1], m[:, 1, 0] = f[:, 0], f[:, 1], f[:, 2], f[:, 2]; return m
print(f'{os.path.basename(tree)}: {name}, {ghz:g} GHz, k radius {k0 * radius:.0f}, skin {zeta:g}, {len(mesh)} triangles; exact answer {told:.0f} s')
for (title, (r, z), out), exact in zip(places, right):
    face = np.array([r * np.cos(np.pi / sides), 0., z]); normal = np.array([out[0], 0, out[1]])
    with open(at('points.csv'), 'w') as f: f.write('x,y,z,roll_x,roll_y,roll_z\n' + ','.join(repr(float(x)) for x in (face[0], 0, z, -out[1] * np.sin(roll), np.cos(roll), out[0] * np.sin(roll))) + '\n')
    vehicle = Vehicle(at('body.grim'), at('body.stl'), units='meters'); vehicle.add_3d_part(at('part.grim'), at('points.csv'), onto_surface=kind in ('ogive', 'round')); built = vehicle.build(at(f'total_{len(os.listdir(folder))}.grim'))
    grid = RcsGrid.load(str(built.features_only_output_path)); order = [list(map(str, grid.polarizations)).index(p) for p in ('VV', 'HH', 'VH')]; got = (np.asarray(grid.rcs)[:, ::-1, 0][:, :, order] / np.sqrt(4 * np.pi)).reshape(-1, 3)
    e = exact.transpose(1, 0, 2).reshape(-1, 3); rise = np.degrees(np.arcsin(np.clip(look @ normal, -1, 1))); lit = rise > .5
    way = unit(look - (look @ normal)[:, None] * normal + 1e-12); across = np.cross(normal, way); inside = np.cross(look, across); turned = np.stack([np.stack([(inside * v).sum(1), (inside * h).sum(1)], 1), np.stack([(across * v).sum(1), (across * h).sum(1)], 1)], 1)
    mine, true = (np.einsum('npi,nij,nqj->npq', turned, two(f), turned) for f in (got, e)); up = np.degrees(np.arctan2(way @ [-out[1], 0, out[0]], np.abs(way[:, 1])))          # 90: toward the upper end, 0: around the body, -90: toward the lower end
    if nose:
        # The part on top of a level body whose nose is the upper end: the two waves in the plane of the part and the axis, and across it.
        a = level(got[:, :2]) - level(e[:, :2]); at_theta = np.degrees(T).ravel(); strong = level(e[:, :2]) > level(e[:, :2])[lit].max(axis=0) - 20; print(f'   {title}, {lit.sum()} looks; within 20 dB of the strongest there, within 3 dB: ' + ', '.join(f'{n} {np.mean(np.abs(a[lit & strong[:, p], p]) < 3):.0%}' for p, n in enumerate(('E along the axis plane', 'E square to it'))))
        for p, n in enumerate(('E in the plane of look and axis', 'E square to it')): print(f'      {n}, median and worst by degrees off the nose: ' + ' '.join(f'{low}-{high}: {np.median(a[s, p]):+.1f} {a[s, p][np.abs(a[s, p]).argmax()]:+.1f} ({np.median(level(e[s, p])):.0f});' for low, high in ((0, 2), (2, 5), (5, 10), (10, 20)) for s in [lit & (at_theta > low) & (at_theta <= high)] if s.any()))
        continue
    words = []
    for p, pol in enumerate(('in the plane', 'square to it')):
        d = level(mine[:, p, p]) - level(true[:, p, p]); parts = []
        for side, pick in (('up', up > 60), ('up at a slant', (up > 25) & (up <= 60)), ('around', np.abs(up) <= 25), ('down at a slant', (up < -25) & (up >= -60)), ('down', up < -60)):
            for low, high in ((.5, 10), (10, 20)):
                s = lit & pick & (rise > low) & (rise <= high)
                if s.any(): parts.append(f'{np.median(d[s]):+.1f}' if low > 1 else f'{side} {np.median(d[s]):+.1f}')
        words.append(f'E {pol}: {np.mean(np.abs(d[lit]) < 3):.0%} within 3 dB, lowest 10 and next 10 degrees: ' + ' '.join(parts).replace(' u', '; u').replace(' a at', ' at').replace(' around', '; around').replace(' down', '; down').replace('; up at', '; up at'))
    print(f'   {title}, {lit.sum()} looks'); print('\n'.join('      ' + w for w in words), flush=True)
print(f'{time.time() - start:.0f} s')
