"""build_time.py CHECKOUT [COPIES=200] [LOOKS=361,31] [GHZ=21] [SIDES=180] [other]: how long Assembly takes to place COPIES fasteners from GHOST's "Fastener in a flat skin" on a tube with an ogive nose, and how much of it goes into the
bend of the skin. LOOKS: azimuths and elevations; GHZ: the number of frequencies from 8 to 12. other: the same part, but not marked as solved in a flat skin."""
import inspect, os, sys, tempfile, time
import numpy as np
tree = os.path.abspath(sys.argv[1]); opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a); here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [tree, tree + '/tools/GHOST', here + '/../UPD-264', here + '/../../cross_review/results/third_round/scripts']; sys.dont_write_bytecode = True
from exact import half_sphere
from ghost_backend.assembly.fields import save_fastener_grim
from GRIM_Backend.assembly.headless import Vehicle
import assembly_lab as lab
copies, (n_az, n_el), n_f, sides = int(opt.get('COPIES', 200)), map(int, opt.get('LOOKS', '361,31').split(',')), int(opt.get('GHZ', 21)), int(opt.get('SIDES', 180)); folder = tempfile.mkdtemp(prefix='build_time_'); at = lambda n: os.path.join(folder, n)
radius, long = .12, .4; big = (radius ** 2 + long ** 2) / (2 * radius); z = np.linspace(long, 0, 41); r = np.sqrt(big ** 2 - z ** 2) - (big - radius); r[0] = 0.; l = np.array([*zip(r, z), *[(radius, -.05 * i) for i in range(1, 41)], (0, -2.)])
w = 2 * np.pi * (np.arange(sides) + .5) / sides; p = np.stack([l[:, None, 0] * np.cos(w), l[:, None, 0] * np.sin(w), np.repeat(l[:, 1:], sides, 1)], -1); q = np.roll(p, -1, 1)
mesh = np.concatenate([np.stack([p[:-1], p[1:], q[1:]], 2).reshape(-1, 3, 3), np.stack([p[:-1], q[1:], q[:-1]], 2).reshape(-1, 3, 3)]); mesh = mesh[np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1) > 1e-14][:, :, [1, 2, 0]]
freq = np.linspace(8, 12, n_f); aspects = np.arange(0., 90.1, 1.); bodies = {}
for f in freq: vv, hh = half_sphere(.003, [], f, aspects)[:2]; bodies[float(f)] = dict(theta_deg=aspects, amp_vv=vv, amp_hh=hh)
takes = 'skin_impedances' in inspect.signature(save_fastener_grim).parameters and 'other' not in sys.argv; save_fastener_grim(bodies, at('part.grim'), **(dict(skin_impedances={float(f): [[0, 0]] * 10 for f in freq}) if takes else {}))
lab.body(at('body.grim'), np.linspace(0, 360, n_az), np.linspace(-30, 30, n_el), list(freq), 1e-6); lab.stl(at('body.stl'), mesh); rng = np.random.default_rng(1)
with open(at('points.csv'), 'w') as f:
    f.write('x,y,z\n')
    for i in range(copies): turn, s = 2 * np.pi * (i % 16) / 16, -1.8 + 1.7 * (i // 16) / max(1, copies // 16); f.write(f'{float(radius * np.sin(turn)):.6f},{float(s):.6f},{float(radius * np.cos(turn)):.6f}\n')
vehicle = Vehicle(at('body.grim'), at('body.stl'), units='meters'); vehicle.add_3d_part(at('part.grim'), at('points.csv'), onto_surface=True); bent = [0.]
try:
    from GRIM_Backend.assembly.calculation import skin_bends; plain = skin_bends.measured_bends
    def timed(*a, **k): t = time.time(); out = plain(*a, **k); bent[0] += time.time() - t; return out
    skin_bends.measured_bends = timed
except ImportError: pass
start, cpu = time.time(), time.process_time(); vehicle.build(at('total.grim')); print(f'{os.path.basename(tree)}{" (not marked)" if not takes else ""}: {copies} copies, {n_az} x {n_el} looks, {n_f} frequencies, {len(mesh)} triangles: {time.time() - start:.1f} s, {time.process_time() - cpu:.1f} s of computing; {bent[0]:.2f} s to measure the bend')
