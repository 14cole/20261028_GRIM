"""UPD-118: gaps around the body, a subtracted 3-D part, and lines from a CSV of points, each against a truth of its own.

    PYTHONPATH=orchestration/checks:TREE:TREE/tools/GHOST python new_parts.py TREE OUT [gap] [piece] [line]
"""
import sys
from pathlib import Path

which = sys.argv[3:] or ['gap', 'piece', 'line']
probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
exec(compile(probe.read_text(encoding='utf-8').split("with p.step('write the parts')")[0], str(probe), 'exec'))
from ghost_backend.assembly import workflow
from ghost_backend.assembly.fields import _load_grim


def body_and_total(**options):
    plan = workflow.prepare_feature_assembly(request('vehicle.grim', **options))
    workflow.execute_feature_assembly(plan)
    return plan, field(plan.features_only_output_path), field(plan.output_path)


if 'gap' in which:
    # Two round bodies that GHOST really solves; the vehicle must be the one with the groove, at any attitude.
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    tube = [(0., .25), (.06, .17), (.06, -.2), (0., -.2)]
    groove = [*tube[:2], (.06, .03), (.05, .03), (.05, .0), (.06, .0), *tube[2:]]
    az, el, nose = np.arange(0., 360., 20.), np.array([-15., 10., 30.]), dict(axis_az_deg=20., axis_el_deg=10., roll_deg=30.)

    def solved(name, line):
        looks_deg = fields.radar_grid_aspects(az, el, nose['axis_az_deg'], nose['axis_el_deg'])
        drawing = dict(title='t', segment_count=1, ibcs=[], dielectrics=[], segments=[dict(
            name='s', seg_type=2, properties=[2, -12, 0, 0, 0],
            point_pairs=[dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(line, line[1:])])])
        found = fields.bodies_from_bor_solver_result(solve_monostatic_rcs_bor(
            drawing, [1.5, 2.], looks_deg.tolist(), geometry_units='meters', workers=2))
        return str(fields.save_monostatic_grim(found, np.array(line), str(p.work / name), azimuths_deg=az, elevations_deg=el, **nose))

    with p.step('gap around the body'):
        solved('plain.grim', tube), solved('grooved.grim', groove)
        ring = dict(name='Joint', with_gap='grooved.grim', without_gap='plain.grim')
        plan, added, total = body_and_total(base_grim='plain.grim', surface_mesh=None, shadow=False, coordinate_units=None, rings=(ring,))
        want = field(p.work / 'grooved.grim')
        print('gap: adds up to', f'{np.abs(added).max() / np.abs(want).max():.2f}', 'of the body; total off by',
              f'{np.abs(total - want).max() / np.abs(want).max():.1e}', plan.validation_warnings)

if 'piece' in which:
    # The owner's way: the vehicle solved in SENTRi with the inlet and without it, subtracted in GRIM, and the
    # one file added to a clean body from the PO Solver. The inlet here is three short wires, so its field is known.
    from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh
    WIRES = [((.31, .12, .05), (.6, .3, .74), .3 - .1j), ((.3, -.2, .1), (-.2, .9, .39), .15j), ((-.1, .4, .2), (.1, .1, .99), -.2)]

    def wires(az, el, ghz):
        """Fields along theta and phi (VV, HH, VH) with the azimuth as phi: +x at 0, +y at 90."""
        a, e = np.meshgrid(np.radians(az), np.radians(el), indexing='ij')
        d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
        theta = np.stack([np.sin(e) * np.cos(a), np.sin(e) * np.sin(a), -np.cos(e)], -1)
        phi = np.stack([-np.sin(a), np.cos(a), 0 * a], -1)
        return sum(size * channels(np.array(along), theta, phi) * np.exp(2j * wavenumber(ghz) * (d @ np.array(at)))[..., None]
                   for at, along, size in WIRES)

    def sentri(name, az, el, with_inlet):
        """A table as SENTRi writes it, with theta and phi, dBsm and phase."""
        columns = {'pp': 1, 'tt': 0, 'pt': 2, 'tp': 2}
        lines = ['freq_MHz,theta_deg,phi_deg,' + ','.join(f'rcs_{c}_dBsm,efield_phase_{c}_deg' for c in columns)]
        for ghz in GHZ:
            values = point_targets(az, el, [ghz], POLS)[:, :, 0] + (wires(az, el, ghz) if with_inlet else 0)
            for i, phi in enumerate(az):
                for j, up in enumerate(el):
                    cells = [1000 * ghz, 90 - up, phi]
                    for c in columns.values():
                        x = np.sqrt(4 * np.pi) * values[i, j, c]
                        cells += [20 * np.log10(abs(x)), np.degrees(np.angle(x))]
                    lines.append(','.join(repr(float(c)) for c in cells))
        (p.work / name).write_text('\n'.join(lines) + '\n')
        return RcsGrid.read_SENTRi(str(p.work / name)).convert_sentri_elevation_to_grim()

    with p.step('3-D part'):
        write_stl('body.stl', deck_body())
        el = np.array([-20., 10., 35.])
        turns = {'0 to 350': np.arange(0., 360., 10.), '-180 to 180': np.arange(-180., 181., 10.)}
        for one, a in turns.items():
            estimate_body_from_mesh(p.work / 'body.stl', units='meters', output_grim=p.work / 'clean.grim',
                                    frequencies_ghz=list(GHZ), azimuths_deg=a, elevations_deg=el)
            clean = field(p.work / 'clean.grim')
            for other, b in turns.items():
                inlet = sentri('with.csv', b, el, True).coherent_subtract(sentri('without.csv', b, el, False))
                inlet.save(p.work / 'inlet.grim')
                plan, added, total = body_and_total(
                    base_grim='clean.grim', surface_mesh=None, shadow=False, coordinate_units=None, nose_azimuth_deg=None,
                    pieces=(dict(name='Inlet', response='inlet.grim'),))
                names = [str(name) for name in RcsGrid.load(str(plan.output_path)).polarizations]
                want = np.stack([wires(a, el, ghz) for ghz in GHZ], 2)
                got = (total - clean)[..., [names.index(name) for name in POLS]]
                off = np.abs(got - want).max(axis=(0, 1, 2)) / np.abs(want).max(axis=(0, 1, 2))
                print(f'part: body {one}, part {other}: channels {names}; VV, HH, VH off by', ', '.join(f'{x:.1e}' for x in off),
                      list(plan.validation_warnings), flush=True)

if 'line' in which:
    from GRIM_Backend.assembly import line_points as lp
    from ghost_backend.geometry.surface import TriangleSurface
    with p.step('lines from a CSV of points'):
        body_file('body.grim'), seam_file('seam.grim'), write_stl('body.stl', deck_body()), write_stl('tube.stl', tube_body(sides=360))

        def laid(name, mesh, rows, limit=1e-3, **options):
            (p.work / name).write_text('\n'.join(rows) + '\n')
            skin = lp.Skin(TriangleSurface(mesh))
            made = [lp.lay_line(line, skin, scale=INCH, limit=limit, **options) for line in lp.read_lines(p.work / name)]
            print(f'  {name}:', lp.check_lines(made, limit, 'inches'))
            return [','.join(row) for each in made for row in lp.line_rows(each, 'seam', each.name or 'line', scale=INCH)], made

        points = [','.join(repr(float(v)) for v in np.divide(at, INCH)) for at in JOINT]
        rows, _made = laid('joint_points.csv', deck_body(), ['x, y, z', *points])
        write_lines('lines.csv', rows)
        # The right side of the drawing is along x normal; flipped, the angle around the line counts from the other side.
        for flip in (False, True):
            plan, added, total = body_and_total(**LINES, line_response_settings={'seam': dict(flip_drawing=flip)})
            view = looks(AZ, EL)
            legs = [(b, a) if flip else (a, b) for a, b in zip(JOINT[:-1], JOINT[1:])]
            want = np.stack([sum(seam_truth(view, f, a, b, UP, behind_block) for a, b in legs) for f in GHZ], 2)
            print(f'line on the deck, flipped {flip}: off by {np.abs(added - want).max() / np.abs(want).max():.1e}')
        # Halfway around a tube from points 45 degrees apart: it must bend with the skin.
        turn = np.radians(np.arange(-90, 91, 45))
        few = ['line,x,y,z', *(f'belt,{float(.2 * np.sin(t) / INCH)!r},{.1 / INCH!r},{float(.2 * np.cos(t) / INCH)!r}' for t in turn)]
        rows, made = laid('belt.csv', tube_body(sides=360), few)
        away = np.hypot(made[0].points[:, 0], made[0].points[:, 2])
        out = made[0].outward.reshape(-1, 3)
        mid = np.repeat(.5 * (made[0].points[:-1] + made[0].points[1:]), 2, 0) * (1, 0, 1)
        print('belt:', len(made[0].points), 'points, radius', away.min(), away.max(), ', least outward along the radius',
              np.sum(out * mid / np.linalg.norm(mid, axis=1)[:, None], 1).min())
        def half_ring(steps, bent=True):
            """The exact field of the belt as so many straight pieces, each with the outward direction of its middle."""
            fine = np.radians(np.linspace(-90, 90, steps + 1))
            ring = .2 * np.column_stack([np.sin(fine), 0 * fine, np.cos(fine)]) + (0, .1, 0)
            return np.stack([sum(seam_truth(looks(AZ, EL), f, a, b, unit((a + b) * (1, 0, 1)), fade_deg=0.)
                                 for a, b in zip(ring[:-1], ring[1:])) for f in GHZ], 2)

        want = half_ring(720)
        print(f'belt: 32 straight pieces of the exact formula are off by {np.abs(half_ring(32) - want).max() / np.abs(want).max():.1e}')
        fine = np.radians(np.linspace(-90, 90, 721))
        out = np.column_stack([np.sin(fine), 0 * fine, np.cos(fine)])
        # The same 32 pieces with the directions of the skin at both ends, not turned square to each piece.
        true = made[0].points * (1, 0, 1)
        skin_ends = line_rows('ring', 'seam', made[0].points, true / np.linalg.norm(true, axis=1)[:, None])
        for word, made_rows in (('as laid', rows), ('as laid, with the directions of the skin at the ends', skin_ends),
                                ('as a placement CSV of 720 pieces', line_rows('ring', 'seam', .2 * out + (0, .1, 0), out))):
            write_lines('lines.csv', made_rows)
            plan, added, total = body_and_total(**LINES, surface_mesh='tube.stl', shadow=False)
            off = np.abs(added - want) / np.abs(want).max()
            at = np.unravel_index(off.argmax(), off.shape)
            print(f'belt {word}: off by {off.max():.1e} of the exact half ring, at azimuth {AZ[at[0]]:g}, elevation {EL[at[1]]:g}, '
                  f'{GHZ[at[2]]:g} GHz, {POLS[at[3]]}; per elevation', off.max(axis=(0, 2, 3)).round(4), 'median', f'{np.median(off):.1e}', list(plan.validation_warnings))
        # Floating points are said, and moved onto the skin when asked.
        up = [','.join(repr(float(v)) for v in np.divide(np.add(at, (0, 0, .004)), INCH)) for at in JOINT]
        laid('floating.csv', deck_body(), ['x, y, z', *up])
        rows, made = laid('floating.csv', deck_body(), ['x, y, z', *up], onto_surface=True)
        print('moved onto the skin: heights', np.unique(made[0].points[:, 2].round(9)))
for problem in p.problems:
    print('PROBLEM', problem)
sys.stdout.flush()
from probe_kit import leave
leave(0)
