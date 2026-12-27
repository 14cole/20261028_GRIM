"""UPD-125, revised: what its new rules make of less usual files.

    PYTHONPATH=orchestration/checks python edges.py CHECKOUT OUT GROOVES

GROOVES is the folder that groove_files.py wrote."""
import json
import shutil
import sys
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_assembly.py'
exec(compile(probe.read_text(encoding='utf-8').split("with p.step('write the parts')")[0], str(probe), 'exec'))
from ghost_backend.assembly import fields as ghost_fields
from ghost_backend.data_tools.cem_tools import grim_native
from GRIM_Backend.assembly.gaps import response_traits, subtract_gap
from GRIM_Backend.datasets.transforms import crop_dataset, offset_db, time_gate, translate_phase_center

work = p.work
for file in Path(sys.argv[3]).glob('*.grim'):
    shutil.copy(file, work / file.name)


def verdict(what, fine, detail=''):
    print('right' if fine else 'WRONG', f'{what}:', detail)


def grid(name):
    return RcsGrid.load(str(work / f'{name}.grim'))


def save(one, name):
    one.save(str(work / f'{name}.grim'))


def moved(name):
    with np.load(work / f'{name}.grim', allow_pickle=False) as data:
        return ghost_fields.phase_center_move({key: data[key] for key in data.files if data[key].ndim == 0}, name)[1]


def attempt(run):
    try:
        return run()
    except Exception as error:
        return f'{type(error).__name__}: {str(error)[:260]}'


print('--- how far a file was moved, after each operation of Plotting that came later')
write_stl('body.stl', deck_body())
body_file('body.grim', **GHOST_FIELD)
body_file('silent.grim', scale=.1)
body_file('said.grim', scale=.1, **GHOST_FIELD)
BY = np.array((.0254, -.0508, .0127))
OPERATIONS = dict(nothing=lambda g: g, crop=lambda g: crop_dataset(g, azimuth_range=(0., 90.)), offset=lambda g: offset_db(g, 1.),
                  shift=lambda g: g.shift_azimuth(90.), again=lambda g: translate_phase_center(g, x_m=.01, y_m=0., z_m=0.),
                  back=lambda g: translate_phase_center(g, x_m=-BY[0], y_m=-BY[1], z_m=-BY[2]),
                  shift_again=lambda g: translate_phase_center(g.shift_azimuth(90.), x_m=.01, y_m=0., z_m=0.),
                  join=lambda g: RcsGrid.join_many(crop_dataset(g, azimuth_range=(0., 90.)), crop_dataset(g, azimuth_range=(91., 180.))))
for name in ('said', 'silent'):
    at = translate_phase_center(grid(name), x_m=BY[0], y_m=BY[1], z_m=BY[2])
    for what, change in OPERATIONS.items():
        got = attempt(lambda: change(at))
        if isinstance(got, str):
            print('     ', name, what, got)
            continue
        save(got, f'{name}_{what}')
        got = moved(f'{name}_{what}')
        want = dict(shift=None, shift_again=None, again=BY + (.01, 0, 0), back=0 * BY).get(what, BY)
        fine = got is None if want is None else got is not None and np.allclose(got, want, atol=1e-9)
        verdict(f'{name}, {what}', fine, 'moved, unknown how far' if got is None else f'moved by {tuple(float(v) for v in np.round(got, 4))} m')

print('--- the note in the axes of the vehicle, for a nose at any azimuth: against the phase of the field itself')
for nose in (0., 30., 90., 215.):
    turned, _ = ghost_fields._attitude(nose, 0., 0.)
    words = workflow._moved_in_vehicle(BY, dict(axis_az_deg=nose, axis_el_deg=0., roll_deg=0.))
    told = np.array([float(v) for v in words[words.index('(') + 1:words.index(')')].split(',')])
    # The vehicle's own directions of a few looks: u.(move in the vehicle's axes) must be u.(move in the file's axes).
    az, el = np.radians(np.arange(0., 360., 40.)), np.radians(17.)
    file_way = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), 0 * az + np.sin(el)], -1)
    n = np.radians(nose)                                     # +y of the vehicle lies at the nose's azimuth, +x to its right
    vehicle_way = np.stack([np.cos(el) * np.sin(n - az), np.cos(el) * np.cos(az - n), 0 * az + np.sin(el)], -1)
    apart = np.abs(vehicle_way @ told * .0254 - file_way @ BY).max()
    verdict(f'nose at azimuth {nose:g}', apart < 2e-5, f'{words}; off by {apart:.1e} m')

print('--- a vehicle on a moved body, and its parts alone')
save(translate_phase_center(grid('body'), x_m=BY[0], y_m=BY[1], z_m=BY[2]), 'body_moved')
plan = workflow.prepare_feature_assembly(request('vehicle.grim', base_grim='body_moved.grim', pieces=(dict(name='inlet', response='said.grim'),)))
workflow.execute_feature_assembly(plan)
shutil.copy(plan.output_path, work / 'stage.grim'), shutil.copy(plan.features_only_output_path, work / 'parts.grim')
for name, want in (('stage', BY), ('parts', None)):
    got = moved(name)
    verdict(f'{name} on a moved body', want is None or got is not None and np.allclose(got, want), f'moved: {got}')
plan = workflow.prepare_feature_assembly(request('two.grim', base_grim='stage.grim', pieces=(dict(name='inlet', response='said_nothing.grim'),)))
print('   second stage says:', [str(each)[:200] for each in plan.validation_warnings if 'moved' in str(each)])

print('--- whole 2-D solutions after other operations')
whole, plate = grid('with'), grid('without')
cases = {'with': (whole, True), 'coherent minus': (whole.coherent_subtract(plate), False), 'crop': (crop_dataset(whole, azimuth_range=(0., 180.)), True),
         'crop of the difference': (crop_dataset(whole.coherent_subtract(plate), azimuth_range=(0., 180.)), False)}
for name, (one, want) in cases.items():
    save(one, 'case')
    traits = response_traits(str(work / 'case.grim'))
    verdict(f'{name} counts as whole' if want else f'{name} does not count as whole', ('whole' in traits) == want, sorted(traits))
gated = attempt(lambda: time_gate(whole, start_m=-.05, stop_m=.05, mode='keep', taper=.1, compensate=False))
if isinstance(gated, str):
    print('   time gate:', gated)
else:
    save(gated, 'gated')
    print('   time gate, only what is near the groove is kept: taken as', sorted(response_traits(str(work / 'gated.grim'))))
(work / 'subtracted study').mkdir(exist_ok=True)
with np.load(work / 'with.grim', allow_pickle=False) as data:
    held = {key: data[key] for key in data.files}
print('   history of a solve:', str(held['history'])[:300])
for text in ('subtract_test.geo', 'plate less groove'):
    np.savez(open(work / 'named.grim', 'wb'), **{**held, 'history': str(held['history']) + f' {text}'})
    print(f'   a solve whose history holds {text!r}: taken as', sorted(response_traits(str(work / 'named.grim'))))

print('--- CEM Tools joins files with different origins')
half = {}
for name, one in (('left', crop_dataset(whole, azimuth_range=(0., 90.))), ('right', crop_dataset(whole, azimuth_range=(91., 180.)))):
    save(one, name)
    save(translate_phase_center(one, x_m=.02, y_m=.03, z_m=0.), f'{name}_moved')
for one, other in (('left', 'right'), ('left_moved', 'right_moved'), ('left_moved', 'right')):
    files = [grim_native.load_grim(work / f'{name}.grim') for name in (one, other)]
    joined = attempt(lambda: grim_native.join_payloads(files, axis='azimuths', labels=[one, other]))
    if isinstance(joined, str):
        verdict(f'{one} with {other}', one == 'left_moved' and other == 'right', joined)
        continue
    grim_native.save_grim_atomic(joined, work / 'joined.grim', overwrite=True)
    got = moved('joined')
    verdict(f'{one} with {other}', (one == 'left' and not got.any()) or (one, other) == ('left_moved', 'right_moved') and np.allclose(got, (.02, .03, 0)), f'moved: {got}')
sys.stdout.flush()
from probe_kit import leave
leave(0)
