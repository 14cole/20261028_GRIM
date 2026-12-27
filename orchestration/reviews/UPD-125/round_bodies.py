"""UPD-125: a round body from GHOST that Phase Center moved, with a gap around it, in the Assembly tab.

    PYTHONPATH=orchestration/checks python round_bodies.py CHECKOUT OUT

A tube is solved by GHOST with and without a groove around it. The body, the pair of the gap, or all of them are moved by
Phase Center, and the vehicle is compared with the solve of the whole body with the groove, moved in the same way.
"""
import sys
from pathlib import Path

here = Path(__file__).resolve()
copies = (here.parents[1] / 'UPD-123' / 'copies.py').read_text(encoding='utf-8')
exec(compile(copies[:copies.index('began = time.time()')], str(here.parents[1] / 'UPD-123' / 'copies.py'), 'exec'))
from GRIM_Backend.datasets.transforms import translate_phase_center
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor


def move(name, out, x=0., y=0., z=0.):
    translate_phase_center(RcsGrid.load(str(p.work / name)), x_m=x, y_m=y, z_m=z).save(str(p.work / out))


# The nose is at azimuth 0, where Assembly looks for it once the file has lost the attitude of the body.
TUBE = [(0., .25), (.06, .17), (.06, -.2), (0., -.2)]
GROOVE = [*TUBE[:2], (.06, .03), (.05, .03), (.05, .0), (.06, .0), *TUBE[2:]]
AROUND, UPWARD, NOSE = np.arange(0., 360., 20.), np.array([-15., 10., 30.]), dict(axis_az_deg=0., axis_el_deg=0., roll_deg=0.)


def solved(name, line):
    aspects = fields.radar_grid_aspects(AROUND, UPWARD, NOSE['axis_az_deg'], NOSE['axis_el_deg'])
    drawing = dict(title='t', segment_count=1, ibcs=[], dielectrics=[], segments=[dict(
        name='s', seg_type=2, properties=[2, -12, 0, 0, 0],
        point_pairs=[dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(line, line[1:])])])
    found = fields.bodies_from_bor_solver_result(solve_monostatic_rcs_bor(drawing, [1.5, 2.], aspects.tolist(), geometry_units='meters', workers=2))
    fields.save_monostatic_grim(found, np.array(line), str(p.work / name), azimuths_deg=AROUND, elevations_deg=UPWARD, **NOSE)


with p.step('solve'):
    solved('plain.grim', TUBE), solved('grooved.grim', GROOVE)
    for name in ('plain', 'grooved'):
        move(f'{name}.grim', f'{name}_moved.grim', .05, 0., .02)
    want, moved_want = field(p.work / 'grooved.grim'), field(p.work / 'grooved_moved.grim')
    gap = np.abs(want - field(p.work / 'plain.grim')).max()
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'Assembly' in tabs.tabText(i)))
    p.pump()

for name, base, pair, truth_ in (('nothing moved', 'plain.grim', ('grooved.grim', 'plain.grim'), want),
                                 ('only the pair moved', 'plain.grim', ('grooved_moved.grim', 'plain_moved.grim'), want),
                                 ('only the body moved', 'plain_moved.grim', ('grooved.grim', 'plain.grim'), moved_want),
                                 ('all files moved', 'plain_moved.grim', ('grooved_moved.grim', 'plain_moved.grim'), moved_want)):
    with p.step(name):
        panel.clear_all()
        settle()
        browse(panel.base_picker, base)
        panel.add_ring(*(str(p.work / file) for file in pair))
        settle()
        allowed, why = panel.build_button.isEnabled(), panel.next_step_label.text()
        if allowed:
            try:
                total = build(f"{name.replace(' ', '_')}.grim")
            except Exception as error:
                allowed, why = False, str(error)
        if not allowed:         # right for a moved body, whose own model Phase Center leaves about the old origin
            print('right' if 'moved' in base else 'WRONG', f'{name}: refused:', why[:400])
            continue
        off = np.abs(total - truth_).max() / gap
        print('right' if off < 1e-3 else 'WRONG', f'{name}: total off by {off:.1e} of what the gap adds; says:', [line[:200] for line in advice().splitlines() if 'Phase Center' in line])

with p.step('a part on the moved round body'):
    point_file(p.work / 'wire.grim', 'wire')
    for base in ('plain.grim', 'plain_moved.grim'):
        panel.clear_all()
        settle()
        browse(panel.base_picker, base)
        choose(panel.coordinate_units, 'inches')
        print(base, 'with a part on it:', add_copies('wire', 'wire.grim', ['2.3622047,0,0'], 'x,y,z')[:300], '| next:', panel.next_step_label.text()[:250])

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
sys.stdout.flush()
from probe_kit import leave
leave(0)
