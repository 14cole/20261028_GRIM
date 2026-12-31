"""head_on_nose.py CHECKOUT WIDTH_IN[,WIDTH_IN...] [GHZ=10] [HIGH=.1] [WIDE=.375] [TUBE=3] [SEAT=top]

A real button head (WIDE and HIGH in inches, metal, its top round) in the middle of a round metal nose of this width in inches, with a tube TUBE inches long behind it and a round
end (TUBE=0: a ball). The skin falls away toward the head's rim. SEAT=top: the head stands HIGH above the middle of the nose, and its wall goes down to the skin; SEAT=rim: it is sunk until
its rim meets the skin. The copy that Assembly puts there from GHOST's "Fastener in a flat skin", against GHOST's solution of nose and head less that of the nose alone. Told for the two polarizations, E in the plane of the look and
the nose's axis (V, the stronger one) and E square to it (H), from straight above down to 1 degree above the head's horizon: the largest difference and the share within 3 dB."""
import os, sys, tempfile, time
own = dict(a.split('=') for a in sys.argv[3:] if '=' in a); widths = [float(w) for w in sys.argv[2].split(',')]; ghz = own.get('GHZ', '10')
here = os.path.dirname(os.path.abspath(__file__)); kit = os.path.join(here, '../UPD-264/on_a_body.py'); sys.argv = [kit, sys.argv[1], 'sphere', '1', f'GHZ={ghz}', 'part=dome']
code = open(kit).read(); mine, __file__ = __file__, kit; exec(compile(code[:code.index('\ndef main():')], kit, 'exec'), globals()); __file__ = mine; sys.dont_write_bytecode = True          # with its own name back, GHOST starts no pool of processes
wide, high, tube = float(own.get('WIDE', .375)) * INCH / 2, float(own.get('HIGH', .1)) * INCH, float(own.get('TUBE', 3)) * INCH; seat = own.get('SEAT', 'top')
ball_outline = outline


def outline(radius, top, first, whole):
    points = ball_outline(radius, top, first, whole)
    if not tube: return points
    front, back = points[points[:, 1] > -radius + 1e-9], points[points[:, 1] < -radius - 1e-9]; n = max(int(np.ceil(tube / (.1 * WAVE))), 1)
    return np.r_[front, np.c_[np.full(n + 1, radius), -radius - np.linspace(0., tube, n + 1)], back - [0., tube]]


def head():
    ball = (wide ** 2 + high ** 2) / (2 * high); t = np.linspace(0., np.arcsin(wide / ball), 13); points = np.c_[ball * np.sin(t), ball * np.cos(t) - (ball - high)]; points[[0, -1], [0, 1]] = 0.
    return [points], wide


def body(present):
    skin = outline(size * WAVE, 0., wide, not present)
    if not present: return [(f'2 {BODY} 0 0 0', skin, False)]
    cap = head()[0][0]; return [(f'2 {BODY} 0 0 0', np.r_[cap, skin] if seat == 'top' else np.r_[cap[:-1] + [0., skin[0, 1]], skin], False)]


from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.bor.fastener import solve_fastener_rcs_bor
from ghost_backend.io.solver_export import export_solver_result
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.datasets.grid import RcsGrid
folder = tempfile.mkdtemp(prefix='head_on_nose_'); at = lambda name: os.path.join(folder, name); az = np.arange(0., 89.1, 1.)
export_solver_result(solve_fastener_rcs_bor(snapshot(drawing()), [GHZ], np.arange(0., 90.1, 1.).tolist(), geometry_units='meters', mesh_certification=False), at('part.grim'), context=dict(solver_kind='bor'))
with open(at('points.csv'), 'w') as file: file.write('x,y,z,roll_x,roll_y,roll_z\n0,0.0,0,0,0,1\n')
for w in widths:
    size = w * INCH / 2 / WAVE; start = time.time(); f = {}
    for name, present in (('with', True), ('body', False)):
        snap = snapshot(body(present)); grid = dict(azimuths_deg=az.tolist(), elevations_deg=[0.], axis_az_deg=0., axis_el_deg=0., roll_deg=0.)
        export_solver_result(solve_monostatic_rcs_bor(snap, [GHZ], az.tolist(), geometry_units='meters'), at(f'{name}{w:g}.grim'), context=dict(solver_kind='bor', radar_grid=grid, snapshot=snap, units='meters'))
    vehicle = Vehicle(at(f'body{w:g}.grim'), units='meters'); vehicle.add_3d_part(at('part.grim'), at('points.csv')); built = vehicle.build(at(f'total{w:g}.grim'))
    for name, path in (('with', at(f'with{w:g}.grim')), ('body', at(f'body{w:g}.grim')), ('added', str(built.features_only_output_path))):
        g = RcsGrid.load(path); f[name] = np.asarray(g.rcs)[:, 0, 0][:, [list(map(str, g.polarizations)).index(c) for c in ('HH', 'VV')]]          # the head's axis lies level: at elevation 0 HH is E in the plane of the look and the axis
    off = 20 * np.log10(np.abs(f['added'] / (f['with'] - f['body']))); worst = [off[np.argmax(np.abs(off[:, p])), p] for p in (0, 1)]
    print(f'{os.path.basename(tree)}: nose {w:4g} in wide ({size:.2f} wavelengths radius, tube {tube / INCH:g} in), {GHZ:g} GHz, seat {seat}: V most {worst[0]:+5.1f} dB, within 3 dB {np.mean(np.abs(off[:, 0]) < 3):4.0%} | H most {worst[1]:+5.1f} dB, {np.mean(np.abs(off[:, 1]) < 3):4.0%} | V at 30, 10, 1 degrees above the horizon {off[60, 0]:+.1f}, {off[80, 0]:+.1f}, {off[89, 0]:+.1f}, straight on {off[0, 0]:+.1f}; {time.time() - start:.0f} s', flush=True)
