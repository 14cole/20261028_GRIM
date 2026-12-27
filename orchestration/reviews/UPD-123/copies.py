"""UPD-123: copies of one 3-D part at the points of a CSV, against the exact field of the turned and moved part.

    PYTHONPATH=orchestration/checks python copies.py CHECKOUT OUT

The part is three short wires over a plate, "solved" with and without them as SENTRi writes it, and subtracted in GRIM.
Everything goes through the Assembly tab: the window for a 3-D part, its CSV, and Build vehicle.
"""
import sys
import time
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))

# In the axes of the solved model: place in meters, direction, size. +Z is away from the skin.
WIRES = [((.012, .006, .004), (.8, .1, .3), .3 - .1j), ((-.008, .015, .010), (-.2, .9, .39), .15j), ((.004, -.012, .018), (.1, .1, .99), -.2)]


def seen(view, ghz, wires=WIRES, turn=np.eye(3), at=np.zeros(3)):
    """The exact field of the wires, turned and then moved to a place on the vehicle."""
    d, v, h = view
    return sum(size * channels(turn @ np.array(along), v, h) * np.exp(2j * wavenumber(ghz) * (d @ (turn @ np.array(place, float) + at)))[..., None]
               for place, along, size in wires)


def solved(name, step=1., lowest=0., polarizations=('pp', 'tt', 'pt', 'tp')):
    """The response of the part alone, from two SENTRi tables of a model that has its origin at the part."""
    phi, theta = np.arange(0., 360. + step, step), np.arange(0., 90. - lowest + step, step)
    view = looks(phi, 90. - theta, (90., 0, 0))                 # phi counts from the model's +X
    column = dict(tt=0, pp=1, tp=2, pt=2)

    def table(file, wires):
        lines = ['freq_MHz,theta_deg,phi_deg,' + ','.join(f'rcs_{c}_dBsm,efield_phase_{c}_deg' for c in polarizations)]
        plate = .05 * np.exp(1j * .3) * np.array([1., 1., .1])
        blocks = []
        for ghz in GHZ:
            f = np.sqrt(4 * np.pi) * (seen(view, ghz, wires or [(np.zeros(3), (0, 0, 1), 0)]) + plate)[..., [column[c] for c in polarizations]]
            a, t = np.meshgrid(phi, theta, indexing='ij')
            cells = np.stack([20 * np.log10(np.abs(f)), np.degrees(np.angle(f))], -1).reshape(a.size, -1)
            blocks.append(np.column_stack([np.full(a.size, 1000 * ghz), t.ravel(), a.ravel(), cells]))
        np.savetxt(p.work / file, np.concatenate(blocks), delimiter=',', header=lines[0], comments='', fmt='%.17g')
        return RcsGrid.read_SENTRi(str(p.work / file)).convert_sentri_elevation_to_grim()

    table('with.csv', WIRES).coherent_subtract(table('without.csv', [])).save(p.work / name)


def turned(normal, angle=None, roll=None):
    """Columns: where the model's X, Y and Z point on the vehicle.

    The angle counts like azimuth, 0 = +x and 90 = +y, and holds as seen from above: X is where the skin cuts the
    vertical plane with that angle. Without it X is the direction along the skin that is closest to the nose.
    """
    z = unit(np.array(normal, float))
    if angle is not None:
        level = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle)), 0.])
        x = np.cross(np.cross(level, UP), z)                    # lies in the vertical plane and in the skin
        x = x * np.sign(x @ level) if np.linalg.norm(x) > 1e-6 else level       # a wall that runs along the angle
    else:
        x = np.array(roll if roll is not None else (0., 1., 0.), float)
        x = x - (x @ z) * z
    x = unit(x)
    return np.column_stack([x, np.cross(z, x), z])


def truth(places, behind=None, az=AZ, el=EL, one_sided=True):
    """places: (at in meters, normal, turn as a matrix)."""
    view = looks(az, el)
    total = 0
    for at, normal, turn in places:
        at, normal = np.array(at, float), unit(np.array(normal, float))
        lit, _read = seen_from(view[0], at, normal, behind, not one_sided)      # the rule of the version for looks along the skin
        total = total + np.stack([seen(view, f, turn=turn, at=at) * lit[..., None] for f in GHZ], 2)
        low = lit & (view[0] @ normal < 0) if one_sided else False
        if np.any(low):                                         # a little below its skin: the part's own field at elevation 0
            d, v, h = (each[low] for each in view)
            level = unit(d - (d @ normal)[:, None] * normal)
            flat = unit(np.cross(normal, level))
            up = unit(normal - (d @ normal)[:, None] * d)
            for i, f in enumerate(GHZ):
                share = 0
                for place, along, size in WIRES:
                    e = turn @ np.array(along)
                    e = (e @ normal) * up + (flat @ e)[:, None] * flat
                    share = share + size * channels(e, v, h) * np.exp(2j * wavenumber(f) * (level @ (turn @ np.array(place)) + d @ at))[:, None]
                total[low, i] += share - seen((d, v, h), f, turn=turn, at=at)
    return total


def right(name, found, wanted, share=1e-3):
    off, peak = np.abs(found - wanted).max(), np.abs(wanted).max()
    print('right' if off <= max(share * peak, 1e-9) else 'WRONG', f'{name}: off by {off / peak:.1e} of the peak' if peak > 1e-9 else f'{name}: nothing is wanted, {off:.1e} found', flush=True)


def rows(places, unit_m=INCH):
    """x, y, z and the angle of each place; an empty one for None."""
    return [','.join([*(repr(float(v)) for v in np.divide(at, unit_m)), '' if angle is None else repr(float(angle))]) for at, _normal, angle in places]


def of(places):
    return [(at, normal, turned(normal, angle)) for at, normal, angle in places]


began = time.time()
solved('latch.grim')
body_file('body.grim')
write_stl('body.stl', deck_body())
write_stl('tube.stl', tube_body())
BODY = field('body.grim')
print('solved', round(time.time() - began, 1), 's', flush=True)

DECK = [((.05, -.1, .1), UP, 0.), ((-.1, -.3, .1), UP, 250.), ((.1, .35, .4), UP, None), ((.1, -.2, -.1), (0, 0, -1), 40.), ((-.2, -.3, .02), (-1, 0, 0), None),
        ((.2, .3, .3), (1, 0, 0), 90.)]
with p.step('on the deck'):
    start_vehicle()
    print('window:', add_copies('latch', 'latch.grim', rows(DECK), 'x,y,z,angle'), '| next:', panel.next_step_label.text())
    right('six copies on top, below and on the sides, the block hides some', build('deck.grim') - BODY, truth(of(DECK), behind_block), 1e-3)
    panel.shadow.setChecked(False)
    settle()
    right('the same with nothing hidden', build('open.grim') - BODY, truth(of(DECK)), 1e-3)
    choose(panel.vehicle_feature_controls['point']['model'], True)
    p.text('advice', advice())

with p.step('mirrored'):
    start_vehicle()
    one_side = [((.05, -.1, .1), UP, 20.), ((.2, -.3, .02), (1, 0, 0), None), ((0., .3, .4), UP, None)]
    add_copies('latch', 'latch.grim', rows(one_side), 'x,y,z,angle')
    panel.show_part('point', 'latch')
    getattr(panel.vehicle_feature_controls['point']['mirror'], 'box', panel.vehicle_feature_controls['point']['mirror']).setChecked(True)
    settle()
    flip = np.diag([-1., 1., 1.])
    total = build('mirrored.grim') - BODY
    # The image of a turned part: every wire at x -> -x. It is no turn of the part, so the matrix has a determinant of -1.
    images = [(flip @ np.array(at), flip @ np.array(normal, float), flip @ turned(normal, angle)) for at, normal, angle in one_side]
    right('a part with its mirror image; the one on the middle line', total, truth(of(one_side) + images[:2], behind_block), 1e-3)
    print('    placed:', [(part.label, part.placed) for part in panel.vehicle_parts()])

with p.step('a round body'):
    start_vehicle('tube.stl')
    middle = lambda strip, y: (np.array([np.sin(a := 2 * np.pi * (strip + .5) / 72), 0., np.cos(a)]) * .2 * np.cos(np.pi / 72) + [0, y, 0], (np.sin(a), 0., np.cos(a)))
    around = [(*middle(strip, y), angle) for strip, y, angle in ((3, .1, 0.), (10, -.2, 90.), (14, .3, 200.), (33, 0., -60.), (50, .2, 90.), (62, -.35, None), (15, -.4, 330.))]
    print('window:', add_copies('latch', 'latch.grim', rows(around), 'x,y,z,angle'), '| next:', panel.next_step_label.text())
    right('seven copies around a tube', build('tube.grim') - BODY, truth(of(around)), 1e-3)

with p.step('a body on a slant'):
    lean = [np.radians(25.), np.radians(-35.)]
    tilt = (np.array([[1, 0, 0], [0, np.cos(lean[0]), -np.sin(lean[0])], [0, np.sin(lean[0]), np.cos(lean[0])]])
            @ np.array([[np.cos(lean[1]), 0, np.sin(lean[1])], [0, 1, 0], [-np.sin(lean[1]), 0, np.cos(lean[1])]]))
    write_stl('slant.stl', tube_body() @ tilt.T)
    start_vehicle('slant.stl')
    slanted = [(tilt @ at, tilt @ np.array(normal), angle) for at, normal, angle in around]
    print('    upward parts of the outward directions:', np.round([n[2] for _a, n, _t in slanted], 2))
    print('window:', add_copies('latch', 'latch.grim', rows(slanted), 'x,y,z,angle'), '| next:', panel.next_step_label.text())
    right('the same on a body that leans to two sides', build('slant.grim') - BODY, truth(of(slanted)), 1e-3)

with p.step('directions given in the CSV'):
    start_vehicle()
    given = [((-.2, -.3, .02), (-1, 0, 0), (0, .5, 1.)), ((.05, .5, 0.), (0, 1, 0), (1., 5., 1.)), ((.05, -.1, .1), UP, (3., 4., 7.))]
    lines = [','.join(repr(float(v)) for v in (*np.divide(at, INCH), *roll)) for at, _normal, roll in given]
    print('window:', add_copies('latch', 'latch.grim', lines, 'x,y,z,roll_x,roll_y,roll_z'))
    wanted = [(at, normal, turned(normal, roll=roll)) for at, normal, roll in given]
    right('on walls, with roll columns', build('walls.grim') - BODY, truth(wanted, behind_block), 1e-3)
    start_vehicle(mesh=None)                                    # a vehicle with parts needs its mesh; main says the same
    lines = [','.join(repr(float(v)) for v in (*np.divide(at, INCH), *normal, *roll)) for at, normal, roll in given]
    print('window without a mesh:', add_copies('latch', 'latch.grim', lines, 'x,y,z,nx,ny,nz,roll_x,roll_y,roll_z'), '| next:', panel.next_step_label.text(),
          '| build allowed:', panel.build_button.isEnabled())

with p.step('in millimeters, floating and moved onto the skin'):
    start_vehicle()
    choose(panel.coordinate_units, 'millimeters')
    high = [((.05, -.1, .1035), UP, 30.), ((-.1, -.3, .1), UP, 250.)]
    print('window:', add_copies('latch', 'latch.grim', rows(high, .001), 'x,y,z,angle'))
    print('    next:', panel.next_step_label.text(), '| build allowed:', panel.build_button.isEnabled())
    panel.show_part('point', 'latch')
    controls = panel.vehicle_feature_controls['point']
    print('    page:', controls['notice'].text(), '| button:', controls['fix'].text())
    controls['fix'].click()
    settle()
    print('    next:', panel.next_step_label.text())
    right('moved onto the skin', build('moved.grim') - BODY, truth(of([((.05, -.1, .1), UP, 30.), high[1]]), behind_block), 1e-3)

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print('dialogs:', [str(each)[:200] for each in p.dialogs[-6:]])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
