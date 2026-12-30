"""on_a_body.py CHECKOUT flat|sphere RADIUS [GHZ=10] [part=rivet|dome|coated] [N=0] [BODY=N]

A copy of a fastener that Assembly puts on a body, against GHOST's full solution of the body with the fastener on its axis.
The fastener comes from "Fastener in a flat skin", its file and the body's go through GRIM as in the tabs: GHOST's export,
a CSV with one point, Vehicle.build. What Assembly adds is set beside the full solution with the fastener less that
without it, at elevations 0 and 30 over azimuth (azimuth 0 looks straight at the fastener).

flat: a round metal block whose flat end has this radius, in wavelengths. sphere: a metal sphere of this radius.
rivet: a metal rivet with a drive hole and an open gap, 0.375 in across. dome: a metal half sphere, 0.1 wavelengths in
radius. coated: the rivet in a skin that has 0.04 in of a lossy coating (eps 8 - 0.5j, mu 1.5 - 0.8j) all over the body.
"""
import json, math, os, sys, tempfile, time
tree, kind, size = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3])
sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
import numpy as np
from ghost_kit import snapshot
opt = dict(a.split('=') for a in sys.argv[4:] if '=' in a)
GHZ, PART, N = float(opt.get('GHZ', 10)), opt.get('part', 'rivet'), opt.get('N', '0')
BODY = opt.get('BODY', N)            # how the two full solutions are meshed, if not as the fastener's plates
WAVE, INCH = 299792458. / GHZ / 1e9, .0254
COAT = .04 * INCH if PART == 'coated' else 0.
LINES = '1 8 -0.5 1.5 -0.8' if PART == 'coated' else ''


def head():
    """The fastener's own outline from its axis to the skin, and where the skin begins."""
    if PART == 'dome':
        t, a = np.radians(np.linspace(0., 90., 19)), .1 * WAVE
        return [np.c_[a * np.sin(t), np.where(t > 1.57, 0., a * np.cos(t))]], a
    r = INCH * np.array([[0., -.08], [.1, -.08], [.1, 0.], [.1875, 0.], [.1875, -.06], [.1995, -.06], [.1995, 0.]])
    if PART == 'coated':
        r[4:6, 1] = -.1 * INCH
        return [r[:-1], None], r[-1, 0]
    return [r], r[-1, 0]


def outline(radius, top, first, whole):
    """The body's skin at ``top`` above the metal's own, from ``first``, the fastener's radius, on: the same points with and without
    the fastener, so that the mesh there is the same. ``whole``: without the fastener, so its place is closed with skin."""
    if kind == 'flat':
        long = WAVE
        points = np.array([[first, top], [radius + top, top], [radius + top, -long - top], [0., -long - top]])
        return np.vstack([[[0., top]], points]) if whole else points
    a = radius + top
    start = math.asin(first / a)
    t = np.linspace(start, np.pi, max(int(np.ceil((np.pi - start) * a / (.1 * WAVE))), 60) + 1)
    if whole:
        t = np.r_[np.linspace(0., start, 4)[:-1], t]
    points = np.c_[a * np.sin(t), a * np.cos(t) - radius]
    points[-1, 0] = 0.
    if whole:
        points[0, 0] = 0.
    return points


def body(present):
    parts, r = head()
    radius = size * WAVE
    p = lambda k, one=0, two=0: f'{k} {BODY} 0 {one} {two}'
    skin = outline(radius, COAT, r, not present)
    # The skin's height at the fastener is that of the drawing, Y = 0, less the little that a sphere falls off to there.
    lift = 0. if kind == 'flat' else outline(radius, COAT, r, False)[0, 1] - COAT
    if not COAT:
        points = skin if not present else np.vstack([parts[0][:-1] + [0., lift], skin])
        return [(p(2), points, False)]
    down = [0., COAT + lift]
    metal = outline(radius, 0., r, not present)
    if not present:
        return [(p(4, 1), metal, False), (p(3, 1), skin, False)]
    own = parts[0] + down
    own = np.vstack([own, metal[:1]])                                   # up the bare wall of the gap to the metal's edge
    return [(p(2), own, False), (p(4, 1), metal, False), (p(3, 1), np.vstack([metal[:1], skin]), False)]


def drawing():
    parts, r = head()
    p = lambda k, one=0: f'{k} {N} 0 {one} 0'
    far = r + .15 * INCH
    if not COAT:
        return [(p(2), np.vstack([parts[0], [[far, 0.]]]), False)]
    return [(p(2), np.vstack([parts[0], [[r, -COAT]]]), False), (p(3, 1), [[r, -COAT], [r, 0.], [far, 0.]], False),
            (p(4, 1), [[r, -COAT], [far, -COAT]], False)]


def main():
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.bor.fastener import solve_fastener_rcs_bor
    from ghost_backend.io.solver_export import export_solver_result
    from GRIM_Backend.assembly.headless import Vehicle
    from GRIM_Backend.datasets.grid import RcsGrid
    folder = tempfile.mkdtemp(prefix='on_a_body_')
    at = lambda name: os.path.join(folder, name)
    start = time.time()
    part = snapshot(drawing(), dielectrics=LINES)
    solved = solve_fastener_rcs_bor(part, [GHZ], np.arange(0., 90.1, 1.).tolist(), geometry_units='meters', mesh_certification=False)
    export_solver_result(solved, at('part.grim'), context=dict(solver_kind='bor'))
    azimuths, elevations = np.arange(-85., 85.1, 5.), np.array([0., 30.])
    seen = np.degrees(np.arccos(np.clip(np.cos(np.radians(elevations))[:, None] * np.cos(np.radians(azimuths)), -1, 1)))
    aspects = np.unique(np.round(seen, 9)).tolist()
    grid = dict(azimuths_deg=azimuths.tolist(), elevations_deg=elevations.tolist(), axis_az_deg=0., axis_el_deg=0., roll_deg=0.)
    for present in (True, False):
        name = snapshot(body(present), dielectrics=LINES)
        result = solve_monostatic_rcs_bor(name, [GHZ], aspects, geometry_units='meters')
        export_solver_result(result, at('with.grim' if present else 'body.grim'),
                             context=dict(solver_kind='bor', radar_grid=grid, snapshot=name, units='meters'))
    with open(at('points.csv'), 'w') as file:
        file.write(f'x,y,z,roll_x,roll_y,roll_z\n0,{COAT!r},0,0,0,1\n')       # the axis is +y here, so the skin faces +y: which way the part turns is the user's
    vehicle = Vehicle(at('body.grim'), units='meters')
    said = vehicle.add_3d_part(at('part.grim'), at('points.csv'))
    built = vehicle.build(at('total.grim'))
    files = {name: RcsGrid.load(path) for name, path in (('with', at('with.grim')), ('body', at('body.grim')),
                                                         ('total', str(built.output_path)), ('added', str(built.features_only_output_path)))}
    order = {name: [list(map(str, g.polarizations)).index(c) for c in ('VV', 'HH', 'VH')] for name, g in files.items()}
    f = {name: np.asarray(g.rcs)[:, :, 0][:, :, order[name]] for name, g in files.items()}
    right, got = f['with'] - f['body'], f['added']
    assert np.allclose(files['added'].azimuths, files['with'].azimuths) and np.allclose(files['added'].elevations, files['with'].elevations)
    level = lambda x: 20 * np.log10(np.abs(x) + 1e-15) + 10 * np.log10(4 * np.pi)
    print(f'{os.path.basename(tree)}: {PART} on a {kind} body of {size:g} wavelengths radius, {GHZ:g} GHz; Assembly says: {said}; {time.time() - start:.0f} s')
    print('   the total is the body and what is added: %.1e off' % (np.abs(f['total'] - f['body'] - f['added']).max() / np.abs(f['added']).max()))
    step = 2
    for e, elevation in enumerate(elevations):
        print(f'   elevation {elevation:g}, azimuth  ' + ''.join('%7.0f' % a for a in azimuths[::step]))
        for c, channel in enumerate(('VV', 'HH', 'VH')):
            if np.abs(right[:, e, c]).max() < 1e-6 * np.abs(right).max():
                print(f'     {channel} is zero: added {np.abs(got[:, e, c]).max() / np.abs(got).max():.1e} of the largest')
                continue
            off, turn = level(got[:, e, c]) - level(right[:, e, c]), np.degrees(np.angle(got[:, e, c] / right[:, e, c]))
            print(f'     {channel} full solution  ' + ''.join('%7.1f' % v for v in level(right[::step, e, c])))
            print(f'     {channel} Assembly, dB off' + ''.join('%7.1f' % v for v in off[::step]))
            print(f'     {channel} its phase, deg  ' + ''.join('%7.0f' % v for v in turn[::step]), flush=True)
            use = level(right[:, e, c]) > level(right[:, :, c]).max() - 30
            print(f'     {channel}: within 3 dB at {np.mean(np.abs(off[use]) < 3):.0%} of the looks, typically {np.median(np.abs(off[use])):.1f} dB off', flush=True)


if __name__ == '__main__':
    main()
