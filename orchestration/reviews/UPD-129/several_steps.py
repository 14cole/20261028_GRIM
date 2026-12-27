"""UPD-129: vehicles that are built in several steps, with changes in Plotting in between, against the exact fields of what each step adds.

    PYTHONPATH=orchestration/checks python several_steps.py CHECKOUT OUT [FOLDER]     # FOLDER: from older_vehicles.py make

A step with nothing entered has to go on from the step before. Where it can't know the direction, the build has to say so.
"""
import json
import shutil
import sys
from pathlib import Path

mine = Path(__file__).resolve().parent / 'body_axes.py'
old = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
exec(compile(mine.read_text(encoding='utf-8').split("with step('a body from a SENTRi table')")[0], str(mine), 'exec'))
contract = 'assembly_angular_coordinate_contract'
piece = (dict(name='inlet', response='small.grim'),)
piece37 = (dict(name='inlet', response='small37.grim'),)


def make(name, body, **options):
    plan = workflow.prepare_feature_assembly(request(name, base_grim=body, **options))
    workflow.execute_feature_assembly(plan)
    return RcsGrid.load(str(plan.output_path))


def said_as_written(name, azimuth, shifted=0.):
    """A file with the direction in its history, as GHOST writes it, shifted in Plotting afterward if asked."""
    body_file(name, az=np.arange(0., 360., 10.), **{contract: fields.ASSEMBLY_RADAR_ANGULAR_CONTRACT}, **GHOST_FIELD)
    grid = RcsGrid.load(str(p.work / name))
    grid.history = f'feature_sum radar-frame coherent axis_az={azimuth:g} axis_el=0 roll=0'
    if shifted:
        grid = grid.shift_azimuth(shifted)
    grid.save(str(p.work / name))


with step('files'):
    sentri('s0.grim', SPOTS), sentri('s37.grim', SPOTS, 37.), sentri('small.grim', INLET), sentri('small37.grim', INLET, 37.)
    body_file('plain.grim', az=np.arange(0., 360., 10.), **GHOST_FIELD)
    mesh_estimate.estimate_body_from_mesh(p.work / 'body.stl', output_grim=p.work / 'po.grim', units='meters', frequencies_ghz=list(GHZ),
                                          azimuths_deg=np.arange(0., 360., 10.), elevations_deg=[-20., 10., 35.])
    said_as_written('said.grim', 90.), said_as_written('said_shifted.grim', 90., -90.)
    for name in 's0', 'po':
        RcsGrid.load(str(p.work / f'{name}.grim')).shift_azimuth(-90.).save(str(p.work / f'{name}_shifted.grim'))
    print('    the shifted files still have the entry:', [contract in RcsGrid.load(str(p.work / f'{name}_shifted.grim')).extra for name in ('said', 's0', 'po')])
    write_lines('other.csv', line_rows('other', 'seam', JOINT, [UP] * 3))

# body, the turn that is entered in the first step (as the azimuth of +y), the azimuth of +y that is true, the part that belongs to it
CASES = {
    'SENTRi, nothing entered': ('s0.grim', None, 90., piece), 'SENTRi model turned by 37': ('s37.grim', 127., 127., piece37),
    'PO': ('po.grim', None, 90., piece), 'says nothing, -90 entered': ('plain.grim', 0., 0., piece), 'says nothing, nothing entered': ('plain.grim', None, 90., piece),
    'says it as GHOST does': ('said.grim', None, 90., piece), 'says it, then shifted by -90, entered': ('said_shifted.grim', 0., 0., piece),
    'SENTRi, shifted by -90, entered': ('s0_shifted.grim', 0., 0., piece), 'PO, shifted by -90, entered': ('po_shifted.grim', 0., 0., piece),
}
with step('three steps: points, line, part in place'):
    for name, (body, entered, north, part) in CASES.items():
        make('one.grim', body, nose_azimuth_deg=entered, **POINTS)
        built(f'{name}: then the line', 'one.grim', north, nose_azimuth_deg=None, parts=('joint',))
        make('two.grim', 'one.grim', nose_azimuth_deg=None, **LINES)
        built(f'{name}: then the line, then the part', 'two.grim', north, spots=INLET, parts=(), nose_azimuth_deg=None, pieces=part)
    for name, (body, entered, north, part) in CASES.items():
        make('one.grim', body, nose_azimuth_deg=entered, pieces=part)
        built(f'{name}: the part first, then points and line', 'one.grim', north, nose_azimuth_deg=None)

CHANGES = {
    'offset by 1 dB': lambda v, body: transforms.offset_db(v, 1.), 'cropped': lambda v, body: transforms.crop_dataset(v, azimuth_range=(20., 300.)),
    'plus the body': lambda v, body: v.coherent_add(body), 'body plus vehicle': lambda v, body: body.coherent_add(v), 'less the body': lambda v, body: v.coherent_subtract(body),
    'joined from two halves': lambda v, body: transforms.join_datasets(transforms.crop_dataset(v, azimuth_range=(0., 170.)), transforms.crop_dataset(v, azimuth_range=(180., 350.))),
    'joined with a half of the body': lambda v, body: transforms.join_datasets(transforms.crop_dataset(v, azimuth_range=(0., 170.)), transforms.crop_dataset(body, azimuth_range=(180., 350.))),
    'on a finer step': lambda v, body: transforms.regrid_axis(v, 'azimuth', values=np.arange(0., 350.1, 5.)),
    'moved by Phase Center and back': lambda v, body: transforms.translate_phase_center(transforms.translate_phase_center(v, x_m=.1, y_m=0., z_m=0.), x_m=-.1, y_m=0., z_m=0.),
}
# Here the first step is out of place, which it has to say, and so has the second.
UNKNOWN = {'says it, then shifted by -90, nothing entered': ('said_shifted.grim', None, 0., piece), 'PO, shifted by -90, nothing entered': ('po_shifted.grim', None, 0., piece)}
with step('changed in Plotting between two steps, nothing entered in the second'):
    for name, (body, entered, north, _part) in {**CASES, **UNKNOWN}.items():
        vehicle, alone = make('one.grim', body, nose_azimuth_deg=entered, **POINTS), RcsGrid.load(str(p.work / body))
        for what, change in CHANGES.items():
            try:
                changed = change(vehicle, alone)
            except Exception as error:
                print(f'    not made: {name}, {what}: {type(error).__name__}: {str(error)[:150]}')
                continue
            changed.save(str(p.work / 'changed.grim'))
            plan = None
            try:
                plan = workflow.prepare_feature_assembly(request('second.grim', base_grim='changed.grim', nose_azimuth_deg=None, **LINES))
                workflow.execute_feature_assembly(plan)
            except Exception as error:
                print(f'    not built: {name}, {what}: {type(error).__name__}: {str(error)[:250]}')
                continue
            grid = RcsGrid.load(str(plan.features_only_output_path))
            truth = exact(grid, north, parts=('joint',))[..., channels_of(grid)]
            off = np.abs(grid.rcs / np.sqrt(4 * np.pi) - truth).max() / np.abs(truth).max()
            notes = {str(each) for each in plan.record_notes}
            asked = [str(each) for each in plan.validation_warnings if str(each) not in notes and ASKS in str(each) or str(each).startswith('changed.grim is taken to have the same axes')]
            kept = [key for key in (contract, 'feature_provenance_json') if key in changed.extra]
            say(off < 2e-3 or bool(asked), f'{name}, {what}: off by {off:.1e}' + (', says what it assumes' if asked else '') + (f'; kept {len(kept)} of 2 entries' if len(kept) < 2 else ''))

with step('the parts of one vehicle as a part in place on another body'):
    for first, (body, entered, north, _part) in CASES.items():
        make('one.grim', body, nose_azimuth_deg=entered, **POINTS)
        shutil.copy(p.work / 'one_parts.grim', p.work / 'as_part.grim')
        for second, (other, turn, there, _part) in CASES.items():
            held, wanted = RcsGrid.load(str(p.work / 'as_part.grim')).elevations, RcsGrid.load(str(p.work / other)).elevations
            if (north - there) % 10 or not np.isin(np.round(wanted, 6), np.round(held, 6)).all():
                continue                    # between the looks of the file, or other elevations
            plan = workflow.prepare_feature_assembly(request('second.grim', base_grim=other, nose_azimuth_deg=turn, pieces=(dict(name='part', response='as_part.grim'),)))
            workflow.execute_feature_assembly(plan)
            grid = RcsGrid.load(str(plan.features_only_output_path))
            names = [name for name in KINDS if name != 'joint']
            one, two = (exact(grid, there, parts=names, behind=block(grown)) for grown in (-1e-6, 1e-6))
            clear = (np.abs(one - two).max(axis=(2, 3)) < 1e-9)[:, :, None, None]
            truth = exact(grid, there, parts=names)[..., channels_of(grid)]
            off = (np.abs(grid.rcs / np.sqrt(4 * np.pi) - truth) * clear).max() / np.abs(truth).max()
            say(off < 2e-3, f'the points of {first!r} on {second!r}: off by {off:.1e}')

if old:
    with step('vehicles of the version before, then the line or the part in place'):
        for name in sorted(old.glob('*_out.grim')):
            if name.name.startswith('round'):
                continue
            records = json.loads(str(np.asarray(RcsGrid.load(str(name)).extra['feature_provenance_json']).item()))
            north = float(records[-1]['vehicle_attitude_deg']['axis_az_deg'])
            shutil.copy(name, p.work / 'before.grim')
            plan = workflow.prepare_feature_assembly(request('second.grim', base_grim='before.grim', nose_azimuth_deg=None, **{**LINES, 'line_locations_csv': 'other.csv'}))
            workflow.execute_feature_assembly(plan)
            grid = RcsGrid.load(str(plan.features_only_output_path))
            truth = exact(grid, north, parts=('joint',))[..., channels_of(grid)]
            off = np.abs(grid.rcs / np.sqrt(4 * np.pi) - truth).max() / np.abs(truth).max()
            asked = [str(each)[:330] for each in plan.validation_warnings if str(each) not in {str(one) for one in plan.record_notes} and 'holds parts that were placed with it turned by' in str(each)]
            say(off < 2e-3 or bool(asked), f'{name.stem}, built with +y at {north:g}, then another line, nothing entered: off by {off:.1e}' + (f', told: {asked[0]}' if asked else ''))

print(bad, 'WRONG')
sys.stdout.flush()
from probe_kit import leave
leave(1 if bad else 0)
