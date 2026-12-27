"""UPD-129: a part from a SENTRi table that stays in place, on a round body from GHOST, whose file records how it lies on the mesh.

    PYTHONPATH=orchestration/checks python round_body.py CHECKOUT OUT

The body's file sees the mesh's +y axis (its nose) at azimuth 0, as GHOST writes it, or at 90, 37 or 180. The part has the axes of the
mesh. Its field is known, so what the vehicle holds beyond the body can be compared, with nothing entered and with the turn entered
that the file records anyway. Another turn has to be refused.
"""
import sys
from pathlib import Path

mine = Path(__file__).resolve().parent / 'body_axes.py'
exec(compile(mine.read_text(encoding='utf-8').split("with step('a body from a SENTRi table')")[0], str(mine), 'exec'))
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor

TUBE = [(0., .25), (.06, .17), (.06, -.2), (0., -.2)]
AROUND, UPWARD = np.arange(0., 360., 20.), np.array([-15., 10., 30.])


def round_body(name, north):
    lies = dict(axis_az_deg=north, axis_el_deg=0., roll_deg=0.)
    aspects = fields.radar_grid_aspects(AROUND, UPWARD, north, 0.)
    drawing = dict(title='t', segment_count=1, ibcs=[], dielectrics=[], segments=[dict(
        name='s', seg_type=2, properties=[2, -12, 0, 0, 0],
        point_pairs=[dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(TUBE, TUBE[1:])])])
    found = fields.bodies_from_bor_solver_result(solve_monostatic_rcs_bor(drawing, list(GHZ), aspects.tolist(), geometry_units='meters', workers=2))
    fields.save_monostatic_grim(found, np.array(TUBE), str(p.work / name), azimuths_deg=AROUND, elevations_deg=UPWARD, **lies)


def vehicle(what, body, north, turn, refused=False):
    entered = {} if turn is None else dict(nose_azimuth_deg=90. + turn)
    out = ''.join(c if c.isalnum() else '_' for c in what) + '.grim'
    try:
        plan = workflow.prepare_feature_assembly(workflow.FeatureAssemblyRequest(
            base_grim=body, base_dir=str(p.work), output_grim=str(p.work / out),
            pieces=[dict(name='inlet', response='small.grim')], **entered))
        workflow.execute_feature_assembly(plan)
    except Exception as error:
        return say(refused and 'records how it lies on the mesh' in str(error), f'{what}: refused: {type(error).__name__}: {str(error)[:260]}')
    if refused:
        return say(False, f'{what}: not refused')
    whole, alone = (RcsGrid.load(str(p.work / name)) for name in (out, body))
    names = [str(each) for each in whole.polarizations]
    base = alone.rcs[..., [[str(each) for each in alone.polarizations].index(name) for name in names]]
    truth = exact(whole, north, INLET)[..., channels_of(whole)]
    off = np.abs((whole.rcs - base) / np.sqrt(4 * np.pi) - truth).max() / np.abs(truth).max()
    say(off < 2e-3, f'{what}: off by {off:.1e} of the peak')
    for line in plan.validation_warnings:
        if any(word in str(line) for word in ('turned', 'axes', 'out of place')):
            print('         says:', str(line)[:260])


with step('files'):
    sentri('small.grim', INLET)
for north in (0., 90., 37., 180.):
    turn = north - 90.
    with step(f'+y at azimuth {north:g}, so turned by {turn:g} from the mesh'):
        if north == 37.:            # the looks of the body have to be looks of the part's table
            sentri('small.grim', INLET, around=np.arange(3., 361., 10.))
        elif north == 180.:
            sentri('small.grim', INLET)
        round_body('round.grim', north)
        vehicle(f'{north:g}, nothing entered', 'round.grim', north, None)
        vehicle(f'{north:g}, the same turn entered', 'round.grim', north, turn)
        vehicle(f'{north:g}, another turn entered', 'round.grim', north, turn + 20., refused=True)

print(bad, 'WRONG')
sys.stdout.flush()
from probe_kit import leave
leave(1 if bad else 0)
