"""UPD-129: parts and points against their exact fields, on body files from every source and with every way to count azimuth.

    PYTHONPATH=orchestration/checks python body_axes.py CHECKOUT OUT

The body is the deck body of probe_assembly.py: a flat deck with a raised block that hides some looks. Three points and a bent
line sit on it, whose exact field is known for every look. The body's file comes from a SENTRi table of a model with the axes of
the mesh or turned from it, from the PO solver, from GHOST or from an earlier build, before and after operations in Plotting.
A part that stays where it was solved ("in place") has a known field too, and comes from a SENTRi table.
"""
import sys
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_assembly.py'
exec(compile(probe.read_text(encoding='utf-8').split("with p.step('write the parts')")[0], str(probe), 'exec'))
from GRIM_Backend.datasets import transforms
from GRIM_Backend.po.calculation import mesh_estimate

bad = 0
KINDS = ('deck', 'left', 'antenna', 'joint')
SPOTS = [((0., .45, .3), .05, (1., 1., .1)), ((-.15, -.4, .1), .03j, (1., .6, 0.)), ((.18, .1, 0.), .02, (.5, 1., .2))]      # the body's own field
INLET = [((.05, .3, .4), .02, (1., .8, .1)), ((-.05, .22, .35), .015j, (.7, 1., 0.))]                                         # a part in place


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


@contextlib.contextmanager
def step(name):
    print('==', name, flush=True)
    try:
        yield
    except Exception:
        import traceback
        say(False, f'{name}: stopped: ' + traceback.format_exc()[-900:])


def scatterers(view, ghz, spots):
    d = view[0]
    return sum(size * np.exp(2j * wavenumber(ghz) * (d @ np.array(at)))[..., None] * np.array(share) for at, size, share in spots)


def channels_of(grid):
    return [('VV', 'HH', 'VH').index({'HV': 'VH'}.get(str(each), str(each))) for each in grid.polarizations]


def block(grown):
    """behind_block of the probe with a block that is larger by `grown` on every side."""
    return lambda r, d: stopped([within(r[:, None, None, i], d[..., i], low - grown, high + grown)
                                 for i, (low, high) in enumerate(((-.2, .2), (.2, .5), (.1, .4)))])


def exact(grid, north, spots=None, parts=KINDS, mirrored=False, behind=behind_block, joint=JOINT):
    """The field at the looks of a file that sees the mesh's +y axis at the azimuth `north`."""
    view = looks(grid.azimuths, grid.elevations, (north, 0, 0))
    if spots:
        return np.stack([scatterers(view, f, spots) for f in grid.frequencies], 2)
    places = [PLACES[name] for name in parts if name != 'joint']
    legs = list(zip(joint[:-1], joint[1:])) if 'joint' in parts else []
    if mirrored:
        flip = lambda v: (-v[0], v[1], v[2])
        places = places + [(kind, flip(at), flip(normal), flip(roll)) for kind, at, normal, roll in places]
        legs = legs + [(flip(b), flip(a)) for a, b in legs]        # its drawing is seen in a mirror too
    return np.stack([point_truth(view, f, places, behind) + sum(seam_truth(view, f, a, b, UP, behind, fade_deg=0.) for a, b in legs)
                     for f in grid.frequencies], 2)


def sentri(name, spots, turn=0., around=np.arange(0., 361., 10.), step=5.):
    """What SENTRi's table gives for a model that was turned counterclockwise by `turn` before it was solved."""
    theta = np.arange(0., 181., step)
    view = looks(around, 90. - theta, (90. + turn, 0, 0))
    a, t = np.meshgrid(around, theta, indexing='ij')
    blocks = []
    for ghz in GHZ:
        f = np.sqrt(4 * np.pi) * scatterers(view, ghz, spots)[..., [1, 0, 2, 2]] + 1e-30
        cells = np.stack([20 * np.log10(np.abs(f)), np.degrees(np.angle(f))], -1).reshape(a.size, -1)
        blocks.append(np.column_stack([np.full(a.size, 1000 * ghz), t.ravel(), a.ravel(), cells]))
    names = [f'rcs_{c}_dBsm,efield_phase_{c}_deg' for c in ('pp', 'tt', 'pt', 'tp')]
    np.savetxt(p.work / 'table.csv', np.concatenate(blocks), delimiter=',', comments='', fmt='%.17g', header='freq_MHz,theta_deg,phi_deg,' + ','.join(names))
    grid = RcsGrid.read_SENTRi(str(p.work / 'table.csv')).convert_sentri_elevation_to_grim()
    grid.save(str(p.work / name))
    return grid


def built(what, body, north, *, wrong_on_purpose=False, told=(), untold=(), spots=None, parts=KINDS, mirrored=False, joint=JOINT, **options):
    """Build, compare what the parts add with the exact field, and look for words in what is said."""
    options = {**(dict(POINTS) if any(name != 'joint' for name in parts) else {}), **(dict(LINES) if 'joint' in parts else {}), **options}
    out = ''.join(c if c.isalnum() else '_' for c in what)[:70] + '.grim'
    try:
        plan = workflow.prepare_feature_assembly(request(out, base_grim=body, **options))
        workflow.execute_feature_assembly(plan)
    except Exception as error:
        say(False, f'{what}: {type(error).__name__}: {str(error)[:300]}')
        return None
    grid = RcsGrid.load(str(plan.features_only_output_path))
    found = grid.rcs / np.sqrt(4 * np.pi)
    truth = 0.
    if parts:
        truth = truth + exact(grid, north, parts=parts, mirrored=mirrored, joint=joint)
    if spots:
        truth = truth + exact(grid, north, spots)
    truth = truth[..., channels_of(grid)]
    clear = True
    if any(name != 'joint' for name in parts):           # a ray through the very edge of the block may count either way
        one, two = (exact(grid, north, parts=[name for name in parts if name != 'joint'], mirrored=mirrored, behind=block(grown)) for grown in (-1e-6, 1e-6))
        clear = (np.abs(one - two).max(axis=(2, 3)) < 1e-9)[:, :, None, None]
    off = (np.abs(found - truth) * clear).max() / np.abs(truth).max()
    total, base = RcsGrid.load(str(plan.output_path)), RcsGrid.load(str(p.work / body))
    pick = lambda one: one.rcs[..., [channels_of(one).index(each) for each in channels_of(grid)]] / np.sqrt(4 * np.pi)
    whole = np.abs(pick(total) - pick(base) - found).max() / np.abs(pick(total)).max()
    notes = {str(each) for each in plan.record_notes}
    says = [('note: ' if str(each) in notes else 'TO CHECK: ') + str(each) for each in plan.validation_warnings]
    about = [each for each in says if any(word in each for word in ('turned', 'counts', 'phi', SAME, ASKS, 'out of place')) and 'library record' not in each]
    missing = [word for word in told if not any(word in each for each in says)]
    extra = [word for word in untold if any(word in each for each in says)]
    fine = (off > .3 if wrong_on_purpose else off < 2e-3) and whole < 1e-6 and not missing and not extra
    say(fine, f'{what}: off by {off:.1e} of the peak' + (' (it has to be: the file says nothing)' if wrong_on_purpose else '')
        + (f'; body plus parts is off by {whole:.1e}' if whole >= 1e-6 else '')
        + (f'; not told: {missing}' if missing else '') + (f'; told: {extra}' if extra else ''))
    for each in about:
        print('        ', each[:330])
    return plan


def refused(what, body, *words, **options):
    try:
        workflow.prepare_feature_assembly(request('refused.grim', base_grim=body, **{**POINTS, **options}))
    except ValueError as error:
        say(all(word in str(error) for word in words), f'{what}: refused: {str(error)[:300]}')
    else:
        say(False, f'{what}: not refused')


SAME, ASKS = 'the same axes as the mesh', 'does not say how it counts azimuth'

write_stl('body.stl', deck_body())
point_file('ball.grim', 'ball'), point_file('wire.grim', 'wire'), seam_file('seam.grim')
write_points('points.csv'), write_lines('lines.csv', line_rows('joint', 'seam', JOINT, [UP] * 3))

with step('a body from a SENTRi table'):
    body = sentri('s0.grim', SPOTS)
    say(np.abs(field(p.work / 's0.grim') - exact(body, 90., SPOTS)[..., channels_of(body)]).max() < 1e-6,
        'the table is read as it was written')
    built('SENTRi, nothing entered', 's0.grim', 90., nose_azimuth_deg=None, told=(f'note: s0.grim is taken to have {SAME}',), untold=(ASKS, 'TO CHECK: s0.grim'))
    built('SENTRi, 0 entered', 's0.grim', 90., nose_azimuth_deg=90., untold=(SAME, ASKS))
    for turn in (37., -90., 180., 270.):
        sentri(f's{turn:g}.grim', SPOTS, turn)
        north = 90. + turn
        built(f'SENTRi, model turned by {turn:g}, entered', f's{turn:g}.grim', north, nose_azimuth_deg=north, untold=(SAME, ASKS))
    built('SENTRi, model turned by 37, nothing entered', 's37.grim', 127., nose_azimuth_deg=None, wrong_on_purpose=True, told=('note: s37.grim is taken',))
    side = ((.05, -.45, .1), (.15, -.2, .1), (.08, .12, .1))
    write_lines('side.csv', line_rows('joint', 'seam', side, [UP] * 3))
    built('SENTRi, parts on both sides', 's0.grim', 90., nose_azimuth_deg=None, mirrored=True, joint=side, line_locations_csv='side.csv',
          point_response_settings={kind: dict(one_sided=True, mirror=True) for kind in ('ball', 'wire')}, line_response_settings={'seam': dict(mirror=True)})

with step('the SENTRi body after operations in Plotting'):
    whole, one = RcsGrid.load(str(p.work / 's0.grim')), RcsGrid.load(str(p.work / 's0.grim'))
    half = {name: transforms.crop_dataset(whole, azimuth_range=limits) for name, limits in (('low', (0., 170.)), ('high', (180., 350.)))}
    small = sentri('small.grim', INLET)
    done = {
        'cropped to 40 to 250 deg': lambda: transforms.crop_dataset(whole, azimuth_range=(40., 250.)),
        'offset by 3 dB': lambda: transforms.offset_db(whole, 3.),
        'less another file': lambda: whole.coherent_subtract(small),
        'joined from two halves': lambda: transforms.join_datasets(half['low'], half['high']),
        'moved by Phase Center and back': lambda: transforms.translate_phase_center(transforms.translate_phase_center(whole, x_m=.1, y_m=0., z_m=0.), x_m=-.1, y_m=0., z_m=0.),
        'on a finer azimuth step': lambda: transforms.regrid_axis(whole, 'azimuth', values=np.arange(0., 350.1, 5.)),
        'wrapped to -180 to 180': lambda: whole.wrap_azimuth('-180_180') if hasattr(whole, 'wrap_azimuth') else None,
        'duplicated': lambda: transforms.duplicate_dataset(whole),
    }
    for what, make in done.items():
        try:
            changed = make()
        except Exception as error:
            print('    not made:', what, type(error).__name__, str(error)[:200])
            continue
        changed.save(str(p.work / 'changed.grim'))
        built(f'SENTRi, {what}', 'changed.grim', 90., nose_azimuth_deg=None, told=(f'changed.grim is taken to have {SAME}',))
    for what, make, north in (('azimuths shifted by -90', lambda: whole.shift_azimuth(-90.), 0.), ('azimuths shifted by 30', lambda: whole.shift_azimuth(30.), 120.)):
        make().save(str(p.work / 'shifted.grim'))
        built(f'SENTRi, {what}, nothing entered', 'shifted.grim', north, nose_azimuth_deg=None, wrong_on_purpose=True, told=('TO CHECK: shifted.grim', ASKS))
        built(f'SENTRi, {what}, entered', 'shifted.grim', north, nose_azimuth_deg=north, untold=(SAME, ASKS))

with step('a body from the PO solver'):
    looks_ = dict(units='meters', frequencies_ghz=list(GHZ), azimuths_deg=np.arange(0., 360., 10.), elevations_deg=[-20., 10., 35.])
    mesh_estimate.estimate_body_from_mesh(p.work / 'body.stl', output_grim=p.work / 'po.grim', **looks_)
    built('PO, nothing entered', 'po.grim', 90., nose_azimuth_deg=None, untold=(SAME, ASKS))
    built('PO, 0 entered', 'po.grim', 90., nose_azimuth_deg=90., untold=(SAME, ASKS))
    refused('PO, another turn entered', 'po.grim', 'records how it lies on the mesh', 'turned by -90 deg', nose_azimuth_deg=0.)
    po = RcsGrid.load(str(p.work / 'po.grim'))
    transforms.crop_dataset(po, azimuth_range=(20., 300.)).save(str(p.work / 'po_part.grim'))
    built('PO, cropped, nothing entered', 'po_part.grim', 90., nose_azimuth_deg=None, untold=(SAME, ASKS))
    po.shift_azimuth(-90.).save(str(p.work / 'po_shifted.grim'))
    built('PO, azimuths shifted by -90, nothing entered', 'po_shifted.grim', 0., nose_azimuth_deg=None, wrong_on_purpose=True, told=(ASKS,))
    built('PO, azimuths shifted by -90, entered', 'po_shifted.grim', 0., nose_azimuth_deg=0., untold=(SAME, ASKS))

with step("a file that says it as GHOST's writer does"):
    for azimuth in (0., 90., 25.):
        place_ = workflow.prepare_feature_assembly(request('made.grim', base_grim='s0.grim', nose_azimuth_deg=azimuth, **POINTS))
        workflow.execute_feature_assembly(place_)
        body_file('said.grim', **{'history': f'feature_sum radar-frame coherent axis_az={azimuth:g} axis_el=0 roll=0',
                                  'assembly_angular_coordinate_contract': fields.ASSEMBLY_RADAR_ANGULAR_CONTRACT}, **GHOST_FIELD)
        grid = RcsGrid.load(str(p.work / 'said.grim'))
        grid.history = f'feature_sum radar-frame coherent axis_az={azimuth:g} axis_el=0 roll=0'
        grid.save(str(p.work / 'said.grim'))
        built(f'history with axis_az={azimuth:g}, nothing entered', 'said.grim', azimuth, nose_azimuth_deg=None, untold=(SAME, ASKS))
        built(f'history with axis_az={azimuth:g}, something else entered', 'said.grim', 200., nose_azimuth_deg=200.,
              told=('TO CHECK: said.grim says that it is', 'Leave the entry blank'))
    body_file('plain.grim', **GHOST_FIELD)
    built('a file that says nothing, nothing entered', 'plain.grim', 90., nose_azimuth_deg=None, told=('TO CHECK: plain.grim', ASKS, 'or -90 if its azimuth 0 is at +y'))
    built('a file that says nothing, -90 entered', 'plain.grim', 0., nose_azimuth_deg=0., untold=(SAME, ASKS))

with step('parts on a vehicle that was built before'):
    for body, north, entered in (('s0.grim', 90., None), ('s37.grim', 127., 127.), ('plain.grim', 0., 0.), ('po.grim', 90., None)):
        first = workflow.prepare_feature_assembly(request('first.grim', base_grim=body, nose_azimuth_deg=entered, **POINTS))
        workflow.execute_feature_assembly(first)
        built(f'points on {body}, then the line, nothing entered', 'first.grim', north, nose_azimuth_deg=None, parts=('joint',), untold=(SAME, ASKS))
        if body != 'po.grim':
            built(f'points on {body}, then the line, another turn entered', 'first.grim', north + 40., nose_azimuth_deg=(north + 40.) % 360., parts=('joint',), told=('holds parts that were placed with it turned by',))
        moved = RcsGrid.load(str(p.work / 'first.grim')).shift_azimuth(20.)
        moved.save(str(p.work / 'first_shifted.grim'))
        built(f'points on {body}, azimuths shifted by 20, then the line, entered', 'first_shifted.grim', north + 20., nose_azimuth_deg=(north + 20.) % 360., parts=('joint',))

with step('a part that stays where it was solved, from a SENTRi table'):
    RcsGrid.load(str(p.work / 's0.grim')).shift_azimuth(-90.).save(str(p.work / 's0_shifted.grim'))
    sentri('small37.grim', INLET, 37., around=np.arange(7., 361., 10.)).shift_azimuth(-37.).save(str(p.work / 'small37_back.grim'))
    piece = (dict(name='inlet', response='small.grim'),)
    built('SENTRi body and part, nothing entered', 's0.grim', 90., spots=INLET, parts=(), nose_azimuth_deg=None, pieces=piece, untold=(SAME, ASKS))
    built('SENTRi body and part, with the points and the line', 's0.grim', 90., spots=INLET, nose_azimuth_deg=None, pieces=piece)
    built('PO body, SENTRi part', 'po.grim', 90., spots=INLET, parts=(), nose_azimuth_deg=None, pieces=piece, untold=(SAME, ASKS))
    tens = np.arange(0., 360., 10.)
    body_file('tens.grim', az=tens, **GHOST_FIELD)
    built('a body that says nothing, -90 entered, SENTRi part with the axes of the mesh', 'tens.grim', 0., spots=INLET, nose_azimuth_deg=0., pieces=piece)
    built('a SENTRi body shifted by -90 in Plotting, -90 entered, SENTRi part as solved', 's0_shifted.grim', 0., spots=INLET, nose_azimuth_deg=0., pieces=piece)
    built('a body that says nothing, nothing entered, SENTRi part', 'tens.grim', 90., spots=INLET, nose_azimuth_deg=None, pieces=piece)
    sentri('small37.grim', INLET, 37.)
    built('only the part was turned by 37 and shifted back in Plotting', 's0.grim', 90., spots=INLET, nose_azimuth_deg=None, pieces=(dict(name='inlet', response='small37_back.grim'),))
    first = workflow.prepare_feature_assembly(request('first37.grim', base_grim='s37.grim', nose_azimuth_deg=127., **POINTS))
    workflow.execute_feature_assembly(first)
    built('a vehicle built on the turned body, then a part from the same turned model, nothing entered', 'first37.grim', 127., spots=INLET, parts=(),
          nose_azimuth_deg=None, pieces=(dict(name='inlet', response='small37.grim'),))
    built('both models turned by 37, entered', 's37.grim', 127., spots=INLET, nose_azimuth_deg=127., pieces=(dict(name='inlet', response='small37.grim'),))
    for azimuth in (0., 90.):
        body_file('said.grim', az=np.arange(0., 360., 10.), **{'assembly_angular_coordinate_contract': fields.ASSEMBLY_RADAR_ANGULAR_CONTRACT}, **GHOST_FIELD)
        grid = RcsGrid.load(str(p.work / 'said.grim'))
        grid.history = f'feature_sum radar-frame coherent axis_az={azimuth:g} axis_el=0 roll=0'
        grid.save(str(p.work / 'said.grim'))
        built(f'a body whose file says +y is at {azimuth:g}, SENTRi part', 'said.grim', azimuth, spots=INLET, nose_azimuth_deg=None, pieces=piece, untold=(ASKS,))
    RcsGrid.load(str(p.work / 'small.grim')).shift_azimuth(-90.).save(str(p.work / 'small_shifted.grim'))
    built('body and part both shifted by -90 in Plotting, entered', 'po_shifted.grim', 0., spots=INLET, nose_azimuth_deg=0., pieces=(dict(name='inlet', response='small_shifted.grim'),))

print(bad, 'WRONG')
sys.stdout.flush()
from probe_kit import leave
leave(1 if bad else 0)
