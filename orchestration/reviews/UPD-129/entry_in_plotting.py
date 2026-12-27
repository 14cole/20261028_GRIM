"""UPD-129 writes the entry assembly_angular_coordinate_contract into every vehicle. What Plotting makes of one with and without it.

    PYTHONPATH=orchestration/checks python entry_in_plotting.py CHECKOUT OUT FOLDER     # FOLDER: from older_vehicles.py make
"""
import sys
from pathlib import Path

mine = Path(__file__).resolve().parent / 'body_axes.py'
old = Path(sys.argv[3]).resolve()
exec(compile(mine.read_text(encoding='utf-8').split("with step('a body from a SENTRi table')")[0], str(mine), 'exec'))
import warnings, shutil
for name in ('body.stl', 'ball.grim', 'wire.grim', 'seam.grim', 'plain.grim'):
    if (old / name).exists():
        shutil.copy(old / name, p.work / name)
if not (p.work / 'ball.grim').exists():
    point_file('ball.grim', 'ball')
point_file('wire.grim', 'wire'), seam_file('seam.grim')
write_points('points.csv'), write_lines('lines.csv', line_rows('joint', 'seam', JOINT, [UP] * 3))
options = {**dict(POINTS), **dict(LINES), 'nose_azimuth_deg': 0.}
plan = workflow.prepare_feature_assembly(request('new.grim', base_grim='plain.grim', **options))
workflow.execute_feature_assembly(plan)
new, parts, body = RcsGrid.load(str(plan.output_path)), RcsGrid.load(str(plan.features_only_output_path)), RcsGrid.load(str(p.work / 'plain.grim'))
KEY = 'assembly_angular_coordinate_contract'
def stripped(grid, name):
    """The same file without the entry, as main writes it."""
    with np.load(grid, allow_pickle=False) as data:
        payload = {k: data[k] for k in data.files if k != KEY}
    with open(p.work / name, 'wb') as out:
        np.savez(out, **payload)
    return RcsGrid.load(str(p.work / name))
print('entry in the new file:', KEY in (new.extra or {}), '| in the parts:', KEY in (parts.extra or {}), '| in the body:', KEY in (body.extra or {}))
before = stripped(plan.output_path, 'before.grim')
print('entry in the file without:', KEY in (before.extra or {}))
main_vehicle = RcsGrid.load(str(old / 'plain_blank_out.grim'))
print('entry in the vehicle saved by main:', KEY in (main_vehicle.extra or {}))
ops = {
    'vehicle less body': lambda v: v.coherent_subtract(body),
    'body less vehicle': lambda v: body.coherent_subtract(v),
    'vehicle plus parts': lambda v: v.coherent_add(parts),
    'body plus vehicle plus parts': lambda v: body.coherent_add_many(v, parts),
    'powers added': lambda v: v.incoherent_add(body),
    'powers subtracted': lambda v: v.incoherent_subtract(body),
    'ratio': lambda v: transforms.coherent_divide(v, body),
    'joined with a part of the body': lambda v: transforms.join_datasets(transforms.crop_dataset(v, azimuth_range=(0., 100.)), transforms.crop_dataset(body, azimuth_range=(180., 300.))),
    'overlap': lambda v: RcsGrid.overlap_many(v, body),
    'aligned to the body': lambda v: v.align_to(body, mode='intersect') if hasattr(v, 'align_to') else None,
    'statistics': lambda v: v.statistics_dataset('mean', axes=('azimuth',)),
    'Phase Center': lambda v: transforms.translate_phase_center(v, x_m=.1, y_m=0., z_m=0.),
    'azimuths shifted': lambda v: v.shift_azimuth(20.),
    'shifted, then less the body': lambda v: v.shift_azimuth(20.).coherent_subtract(body.shift_azimuth(20.)),
    'duplicated': lambda v: transforms.duplicate_dataset(v),
    'finer': lambda v: transforms.regrid_axis(v, 'azimuth', values=np.arange(0., 340.1, 5.)),
}
def outcome(make, vehicle):
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always')
        try:
            made = make(vehicle)
        except Exception as error:
            return None, f'{type(error).__name__}: {str(error)[:200]}', []
    if isinstance(made, (tuple, list)):
        made = made[0]
    return made, '', sorted({str(w.message)[:200] for w in seen})
for name, make in ops.items():
    (a, wrong_a, said_a), (b, wrong_b, said_b) = outcome(make, before), outcome(make, new)
    if a is None or b is None:
        say(wrong_a == wrong_b, f'{name}: both stop: {wrong_a!r} | {wrong_b!r}')
        continue
    same = a.rcs_power.shape == b.rcs_power.shape and np.array_equal(np.asarray(a.rcs_power), np.asarray(b.rcs_power), equal_nan=True) and np.array_equal(np.asarray(a.rcs_phase), np.asarray(b.rcs_phase), equal_nan=True)
    keys_a, keys_b = {k for k in (a.extra or {})}, {k for k in (b.extra or {})}
    say(same and said_a == said_b and keys_a <= keys_b and keys_b - keys_a <= {KEY},
        f'{name}: the same numbers: {same}; messages {"the same" if said_a == said_b else (said_a, said_b)}; only without the entry {sorted(keys_a - keys_b)}, only with it {sorted(keys_b - keys_a)}')
print(bad, 'WRONG'); sys.stdout.flush()
from probe_kit import leave
leave(1 if bad else 0)
