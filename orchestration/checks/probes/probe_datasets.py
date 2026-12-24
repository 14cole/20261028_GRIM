"""Datasets: every file format, the dataset operations and the Datasets sidebar.

The input files are written here from each format's documented layout and hold the
exact field of fixed point scatterers. What GRIM reads, combines and exports is
therefore compared with numbers GRIM never computed.
"""
from probe_kit import Probe, point_targets

p = Probe('datasets')

import csv
import json
import pathlib
import re
import struct
import tempfile

import numpy as np

from GRIM_Backend.datasets import transforms as ops
from GRIM_Backend.datasets.combine import combine_datasets
from GRIM_Backend.datasets.coordinates import rotate_wedge_jones_to_conic, wedge_to_conic_geometry_deg
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.result_storage import operation_result_storage
from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
from GRIM_Backend.datasets.statistics_boxes import box_specs
from GRIM_Backend.datasets.storage_registry import dataset_storage_bytes
from GRIM_Backend.io import loaders
from GRIM_Backend.io.batch import save_dataset_batch
from GRIM_Backend.io.csv import write_flat_csv
from GRIM_Backend.io.loaders import load_dataset, load_folder
from GRIM_Backend.io.mapped_table import MAGNITUDE_FORMATS, grid_from_mapped_rows

tempfile.tempdir = str(p.work)      # scratch files of the suite disappear together with the probe's folder
C = 299792458.0
AZ, EL, F = np.array([-170., -60., 0., 45., 120.]), np.array([-20., 0., 35.]), np.array([2., 3.1, 10.])
POLS = ['VV', 'HV', 'VH', 'HH']
UNITS = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'}


# --- comparing and recording -------------------------------------------------
def dataset(az=AZ, el=EL, f=F, pols=('VV', 'HH'), field=None, units=(), **more):
    """A GRIM dataset holding the exact field of the point scatterers."""
    field = point_targets(az, el, f, pols) if field is None else field
    return RcsGrid(az, el, f, list(pols), rcs=field, units={**UNITS, **dict(units)}, **more)


def misfit(got, truth):
    """Largest error against the peak of the truth; infinite when shape or missing cells differ."""
    got, truth = np.asarray(got), np.asarray(truth)
    if got.shape != truth.shape:
        return np.inf
    there = np.isfinite(truth)
    if not np.array_equal(np.isfinite(got), there):
        return np.inf
    return float(np.abs(got[there] - truth[there]).max(initial=0) / (np.abs(truth[there]).max(initial=0) or 1))


def near(name, got, truth, tol=1e-12):
    error = misfit(got, truth)
    p.check(name, error <= tol, f'largest error {error:.1e} of peak, allowed {tol:.0e}')


def agrees(name, grid, az, el, f, pols, truth, tol=1e-12):
    """Check axes, channels (in any order) and samples. A complex truth is a field, a real one is linear power."""
    found = list(map(str, grid.polarizations))
    if sorted(found) != sorted(pols):
        return p.check(name, False, f'channels are {found}')
    truth = truth[..., [list(pols).index(channel) for channel in found]]
    pairs = {'azimuth': (grid.azimuths, az), 'elevation': (grid.elevations, el), 'frequency': (grid.frequencies, f),
             'samples': (grid.rcs if np.iscomplexobj(truth) else grid.power, truth)}
    errors = {part: misfit(*pair) for part, pair in pairs.items()}
    p.check(name, max(errors.values()) <= tol, ', '.join(f'{part} is off by {e:.1e}' for part, e in errors.items()))


def record(name, grid):
    """Record what an engineer reads off a dataset: axes, levels, field, labels and history."""
    for axis in UNITS:
        p.value(f'{name}: {axis}', grid.get_axis(axis))
    p.value(f'{name}: power', grid.power)
    if grid.phase_coverage() != 'none':
        p.value(f'{name}: field', grid.rcs)
    p.text(f'{name}: labels', f"{' '.join(grid.polarizations)}, {grid.storage_kind}, "
                              f'{json.dumps(grid.units, sort_keys=True)}')
    p.text(f'{name}: history', grid.history)


def message(name, text):
    """Record a message with its numbers cut to six digits, so that rounding alone does not change it."""
    p.text(name, re.sub(r'\d+\.\d{7,}', lambda number: f'{float(number[0]):.6g}', str(text)))


def refused(name, action, kind=ValueError):
    """A wrong input must stop with a message instead of giving numbers."""
    try:
        action()
    except kind as error:
        message(f'{name}: message', error)
        p.check(f'{name} is refused', True)
    else:
        p.check(f'{name} is refused', False, 'it was accepted')


# --- writing input files -----------------------------------------------------
def at(name):
    """Path of a file in the probe's own folder."""
    return str(p.work / name)


def db(value):
    """Level of a field in dB; an exact zero is -inf."""
    with np.errstate(divide='ignore'):
        return 20 * np.log10(np.abs(value))


def degrees(value):
    return np.degrees(np.angle(value))


def write_table(name, header, rows, sep=','):
    """Write a text table in which numbers keep all their digits."""
    lines = (sep.join(c if isinstance(c, str) else f'{c:.17g}' for c in row) for row in rows)
    (p.work / name).write_text('\n'.join([*header, *lines]) + '\n', encoding='utf-8')
    return at(name)


def shuffled(shape):
    """Every index once, in a fixed order that no reader may rely on."""
    order = list(np.ndindex(shape))
    np.random.default_rng(1).shuffle(order)
    return [tuple(index) for index in order]


def pio_file(name, x, y, field, kind='<c8', footer=b'', **header):
    """Pioneer: key=value text, then the samples with azimuth varying fastest."""
    fields = {'Name': 'probe', 'XSize': len(x), 'XName': 'azimuth', 'XUnits': 'deg', 'YSize': len(y),
              'YName': 'frequency', 'YUnits': 'GHz', 'XVals': ':'.join(f'{v:.17g}' for v in x),
              'YVals': ':'.join(f'{v:.17g}' for v in y), 'Type': 'Complex', 'Precision': 'Single',
              'Order': 'Little Endian', 'DataFormat': 'Binary', **header}
    text = ''.join(f'{k}={v}\n' for k, v in fields.items() if v is not None)
    text += f'Offset={len(text) + 18:010d}\n'
    (p.work / name).write_bytes(text.encode() + np.asarray(field).astype(kind).tobytes('F') + footer)
    return at(name)


def ptm_file(name, start, step, f, field, order='<'):
    """PTM: a 291-byte header padded to one block, then one complex64 block per aspect."""
    head = struct.pack(order + '9i9f', len(field), 0, 0, 0, 0, 0, 0, 0, 1, start, step, (f[0] + f[-1]) / 2,
                       f[-1] - f[0], 1.5, 12.5, -2., 0., 0.)
    for text, width in ((b'HH', 2), (b'PLATE', 50), (b'NOSE UP', 50), (b'PROBE', 46)):
        head += text.ljust(width, b'*')
    head += struct.pack(order + 'i', len(f)) + b'run7.ptm'.ljust(50, b'*') + b'01JAN2020' + b'12:00:00'
    (p.work / name).write_bytes(head.ljust(8 * len(f), b'\0') + field.astype(order + 'c8').tobytes())
    return at(name)


def ss_file(name, az, el, f, field, *, incident=None, listed=False, slots=0, scan=(0., 0., 0)):
    """Xpatch .ss: one big-endian record per look, holding VV, VH, HV and HH at every frequency."""
    n, c = len(f), 648 + 256 * slots
    head = bytearray(c + 588 + 4 * n * listed)
    head[10:11] = b'1' if slots else b'0'
    for place, value in ((0, len(head)), (4, 408 + 32 * n), (c + 80, n), (c + 424, 1 + listed), (c + 436, n),
                         (c + 456, 2 if incident else 1), (c + 480, scan[2]), (c + 504, scan[2])):
        struct.pack_into('>i', head, place, value)
    for place, value in ((c + 428, f[0]), (c + 432, f[-1]), (c + 472, scan[0]), (c + 476, scan[1]),
                         (c + 496, scan[0]), (c + 500, scan[1])):
        struct.pack_into('>f', head, place, value)
    if listed:
        struct.pack_into(f'>{n}f', head, c + 588, *f)
    with open(p.work / name, 'wb') as file:
        for i, j in np.ndindex(len(az), len(el)):
            look = bytearray(408)
            struct.pack_into('>4f', look, 280, *(incident or (az[i], el[j])), az[i], el[j])
            file.write(head + look + field[i, j][:, [0, 2, 1, 3]].astype('>c8').tobytes())
    return at(name)


# --- native files ------------------------------------------------------------
FILES = {}      # name -> path of every file that loads; the disk and folder checks use them again

with p.step('native files'):
    field = point_targets(AZ, EL, F, POLS)
    field[1, 0, 2, 3] = field[4, 2, 0, 1] = np.nan
    grid = dataset(pols=POLS, field=field, history='made by the probe', source_path='bench run 7',
                   extra={'operator_note': 'keep me', 'time_convention': 'exp(+jwt)', 'weights': np.arange(3.)})
    for packing in (True, False, 'auto'):
        path = grid.save(at(f'native {packing}'), compressed=packing)
        back = load_dataset(path)
        p.check(f'native file, compressed={packing}, returns every bit',
                np.array_equal(back.rcs, field, equal_nan=True) and back.rcs.dtype == field.dtype
                and all(np.array_equal(back.get_axis(a), grid.get_axis(a)) for a in UNITS)
                and list(back.polarizations) == POLS and back.history == grid.history
                and back.source_path == grid.source_path and str(back.extra['operator_note']) == 'keep me'
                and np.array_equal(back.extra['weights'], np.arange(3.)))
    record('native file', back)
    p.value('native file: levels in dBsm', back.rcs_to_dbsm(back.rcs))
    FILES['native'] = path
    part = load_dataset(path, selection={'azimuth': (-60, 45), 'frequency': (3, 11), 'polarization': ['HH', 'VV']})
    record('native region', part)
    agrees('native region holds the selected samples', part, AZ[1:4], EL, F[1:], ['VV', 'HH'],
           field[1:4, :, 1:][..., [0, 3]], 0)

    power_only = RcsGrid(AZ, EL, F, ['VV'], rcs_power=np.abs(field[..., :1]) ** 2, units=UNITS)
    FILES['native power'] = power_only.save(at('power only'))
    back = load_dataset(FILES['native power'])
    record('native power file', back)
    p.check('a power file stays without phase', back.phase_coverage() == 'none' and np.isnan(back.phase).all())
    near('a power file keeps its levels', back.power, np.abs(field[..., :1]) ** 2, 0)

    # A native file may hold its axes in any order, and keeps it.
    backwards = dataset(AZ[::-1], EL, F[[2, 0, 1]])
    agrees('native file with unsorted axes', load_dataset(backwards.save(at('backwards'))), AZ[::-1], EL,
           F[[2, 0, 1]], ['VV', 'HH'], point_targets(AZ[::-1], EL, F[[2, 0, 1]]), 0)

with p.step('older native files'):
    def archive(name, **arrays):
        """An .grim file is a NumPy archive; older GRIM and GHOST versions wrote these arrays."""
        with open(p.work / name, 'wb') as file:
            np.savez(file, azimuths=AZ, elevations=EL, frequencies=F, polarizations=np.array(['VV', 'HH']), **arrays)
        return at(name)

    field = point_targets(AZ, EL, F)
    FILES['version 1'] = archive('version1.grim', rcs_power=np.abs(field) ** 2, rcs_phase=np.angle(field),
                                 units=json.dumps(UNITS), history='version 1', source_path='')
    back = load_dataset(FILES['version 1'])
    record('version 1 file', back)
    agrees('version 1 file', back, AZ, EL, F, ['VV', 'HH'], field)
    # GHOST keeps its raw far field A: a 3-D cross section is 4 pi |A|^2, a 2-D width is |A|^2 / (4 k).
    k = 2 * np.pi * F * 1e9 / C
    for quantity, level, gain in (('sigma_3d', 'dBsm', np.full(3, 4 * np.pi)), ('sigma_2d', 'dBke', 1 / (4 * k))):
        path = archive(f'raw {quantity}.grim', rcs_complex=field, grim_format_version=2, storage_kind='complex',
                       storage_domain='raw_field', history='', source_path='',
                       units=json.dumps({**UNITS, 'rcs_linear_quantity': quantity, 'rcs_log_unit': level}))
        FILES[f'raw {quantity}'] = path
        back = load_dataset(path)
        record(f'GHOST raw {quantity} file', back)
        near(f'GHOST raw {quantity} file has the right level', back.power,
             np.abs(field) ** 2 * gain[None, None, :, None])
    path = archive('delta.grim', rcs_amp_real=field.real, rcs_amp_imag=field.imag, rcs_power=np.abs(field) ** 2,
                   rcs_phase=np.angle(field), rcs_domain='delta', power_domain='delta_amp_sq', history='',
                   source_path='', units=json.dumps(UNITS))
    back = load_dataset(path)
    record('GHOST delta file', back)
    agrees('GHOST delta file is already a physical field', back, AZ, EL, F, ['VV', 'HH'], field)

with p.step('wrong native files'):
    good = dict(rcs_power=np.abs(field) ** 2, rcs_phase=np.angle(field), units=json.dumps(UNITS), history='',
                source_path='')
    refused('negative power in a native file', lambda: load_dataset(archive('negative.grim', **{
        **good, 'rcs_power': -good['rcs_power']})))
    refused('a native file with a repeated azimuth', lambda: RcsGrid(
        AZ * 0, EL, F, ['VV', 'HH'], rcs=field, units=UNITS).save(at('twice.grim')))
    refused('a native file with a short array', lambda: load_dataset(archive('short.grim', **{
        **good, 'rcs_power': good['rcs_power'][1:]})))
    refused('an unknown frequency unit in a native file', lambda: load_dataset(archive('unit.grim', **{
        **good, 'units': json.dumps({**UNITS, 'frequency': 'rpm'})})))
    whole = (p.work / 'native True.grim').read_bytes()
    (p.work / 'cut.grim').write_bytes(whole[:len(whole) // 2])
    refused('half a native file', lambda: load_dataset(at('cut.grim')), Exception)

# --- text tables -------------------------------------------------------------
with p.step('flat CSV'):
    field = point_targets(AZ, EL, F, POLS)
    field[2, 1, 1, 0] = 0
    order = shuffled(field.shape)
    header = ['grim_csv_schema', 'azimuth', 'azimuth_unit', 'elevation', 'elevation_unit', 'frequency',
              'frequency_unit', 'polarization', 'rcs_linear_quantity', 'rcs_log_unit', 'angular_coordinate_system',
              'time_convention', 'magnitude_power_linear', 'magnitude_dbsm', 'phase_deg']
    # Radians, megahertz, both magnitude columns, an exact zero and one missing row, in no useful order.
    rows = [('grim.flat-rcs.v1', np.radians(AZ[i]), 'rad', np.radians(EL[j]), 'rad', F[k] * 1e3, 'MHz', POLS[l],
             'sigma_3d', 'dBsm', 'conic', 'exp(+jwt)', abs(field[i, j, k, l]) ** 2, db(field[i, j, k, l]),
             degrees(field[i, j, k, l])) for i, j, k, l in order if (i, j, k, l) != (4, 0, 2, 1)]
    FILES['flat CSV'] = write_table('flat.csv', [','.join(header)], rows)
    truth = field.copy()
    truth[4, 0, 2, 1] = np.nan
    back = load_dataset(FILES['flat CSV'])
    record('flat CSV', back)
    agrees('flat CSV in radians and MHz', back, np.radians(AZ), np.radians(EL), F * 1e3, POLS, truth)
    refused('a CSV whose two magnitude columns disagree', lambda: load_dataset(write_table(
        'disagree.csv', [','.join(header)], [(*rows[0][:-3], 2., 0., 0.), *rows[1:]])))
    refused('a CSV with conflicting repeated samples', lambda: load_dataset(write_table(
        'repeat.csv', [','.join(header)], [*rows, (*rows[3][:-3], 9., db(3.), 0.)])))
    refused('a CSV with a cut row', lambda: load_dataset(write_table(
        'cut.csv', [','.join(header)], [*rows, rows[0][:9]])))
    same = load_dataset(write_table('same.csv', [','.join(header)], [*rows, *rows[:5]]))
    p.check('equal repeated samples count once', np.array_equal(same.rcs, back.rcs, equal_nan=True))

with p.step('older CSV layouts'):
    field = point_targets(AZ, EL, F, ['VV'])[..., 0]
    order = shuffled(field.shape)
    plain = 'azimuth,elevation,frequency,polarization,magnitude_linear,phase_deg'
    for unit, scale in (('Hz', 1e9), ('MHz', 1e3), ('GHz', 1.)):
        # No unit column: GRIM infers it from the size of the numbers and warns.
        FILES[f'CSV in {unit}'] = write_table(f'plain {unit}.csv', [plain], [
            (AZ[i], EL[j], F[k] * scale, 'VV', abs(field[i, j, k]) ** 2, degrees(field[i, j, k])) for i, j, k in order])
        back = load_dataset(FILES[f'CSV in {unit}'])
        record(f'CSV without units, in {unit}', back)
        agrees(f'CSV without units, in {unit}', back, AZ, EL, F * scale, ['VV'], field[..., None])
    back = load_dataset(FILES['CSV in GHz'], declared_units={'frequency': 'MHz'})
    p.text('CSV with a declared unit', json.dumps(back.units, sort_keys=True))
    # The computational solvers' table holds a field amplitude, which GRIM squares.
    FILES['CEM CSV'] = write_table(
        'cem.csv', ['azimuth_deg,elevation_deg,frequency_ghz,polarization,magnitude_linear,phase_deg'],
        [(AZ[i], EL[j], F[k], 'VV', abs(field[i, j, k]), degrees(field[i, j, k])) for i, j, k in order])
    back = load_dataset(FILES['CEM CSV'])
    record('CSV with field amplitudes', back)
    agrees('CSV with field amplitudes', back, AZ, EL, F, ['VV'], field[..., None])
    FILES['tab table'] = write_table(
        'levels.tsv', ['azimuth\televation\tfrequency\tpolarization\tmagnitude_dbsm'],
        [(AZ[i], EL[j], F[k], 'VV', db(field[i, j, k])) for i, j, k in order], sep='\t')
    back = load_dataset(FILES['tab table'])
    record('tab table with levels only', back)
    p.check('a table without phase has unknown phase', back.phase_coverage() == 'none')
    near('tab table with levels only', back.power[..., 0], np.abs(field) ** 2)
    for name, top, body in (
            ('an infinite CSV magnitude', plain, (0., 0., 9., 'VV', 'inf', 0.)),
            ('a CSV word instead of a number', plain, (0., 'top', 9., 'VV', 1., 0.)),
            ('a negative CSV frequency', plain, (0., 0., -9., 'VV', 1., 0.)),
            ('a CSV without magnitudes', 'azimuth,elevation,frequency,polarization', (0., 0., 9., 'VV'))):
        refused(name, lambda: load_dataset(write_table('wrong.csv', [top], [body])))
    (p.work / 'latin.csv').write_bytes(plain.encode() + b'\n0,0,9,V\xb0,1,0\n')
    refused('a CSV that is not UTF-8', lambda: load_dataset(at('latin.csv')))

with p.step('CSV export'):
    field = point_targets(AZ, EL, F)
    field[3, 1, 2, 0], field[1, 0, 0, 1] = 0, np.nan
    cases = {'sigma_3d': ('dBsm', 'dbsm', np.ones(3)), 'sigma_2d': ('dBke', 'dbke', 2 * np.pi * F * 1e9 / C),
             'power_ratio': ('dB', 'db', np.ones(3))}
    for quantity, (level, scale, factor) in cases.items():
        grid = dataset(field=field, units={'rcs_linear_quantity': quantity, 'rcs_log_unit': level})
        for name, options in (('linear', {'scale': 'linear', 'include_phase': True}),
                              ('level', {'scale': scale, 'include_phase': True}),
                              ('simple', {'scale': scale, 'simple': True})):
            path = at(f'{quantity} {name}.csv')
            write_flat_csv(grid, path, **options)
            with open(path, newline='', encoding='utf-8') as file:
                lines = list(csv.DictReader(file))
            column = next(c for c in lines[0] if c.startswith('magnitude') and not c.endswith('unit'))
            p.text(f'exported {quantity} CSV, {name}: first row',
                   ', '.join(f'{k}={v}' for k, v in lines[0].items() if k not in (column, 'phase', 'phase_deg')))
            values = np.array([float(r[column] or 'nan') for r in lines]).reshape(field.shape)
            truth = np.abs(field) ** 2
            if name != 'linear':
                with np.errstate(divide='ignore'):
                    truth = 10 * np.log10(truth * factor[None, None, :, None])
            p.value(f'exported {quantity} CSV, {name}: {column}', values)
            near(f'exported {quantity} CSV, {name}, holds the right numbers', values, truth)
            p.check(f'exported {quantity} CSV, {name}, keeps zero and missing apart',
                    values[3, 1, 2, 0] == (0 if name == 'linear' else -np.inf) and np.isnan(values[1, 0, 0, 1]))
            back = load_dataset(path)
            agrees(f'exported {quantity} CSV, {name}, loads back', back, AZ, EL, F, ['VV', 'HH'], field)
            p.check(f'exported {quantity} CSV, {name}, keeps its quantity', back.linear_quantity() == quantity)
        FILES[f'{quantity} export'] = path
    refused('a 2-D width exported as dBsm', lambda: write_flat_csv(dataset(units={
        'rcs_linear_quantity': 'sigma_2d', 'rcs_log_unit': 'dBke'}), at('no.csv'), scale='dbsm'))

with p.step('labeled columns'):
    # What the import dialog hands over once the user has said what each column holds.
    field = point_targets(AZ, [0.], F, ['HH'])[:, 0, :, 0]
    width = 2 * np.pi * F * 1e9 / C
    convert = {
        'RCS power (m²)': np.abs(field) ** 2, 'RCS amplitude (sqrt(m²))': np.abs(field), 'RCS (dBsm)': db(field),
        'Scattering width (m)': np.abs(field) ** 2, 'Scattering width (dBke)': db(field) + 10 * np.log10(width),
        'Power ratio': np.abs(field) ** 2, 'Amplitude ratio': np.abs(field), 'Power ratio (dB)': db(field)}
    p.text('magnitude choices', ' | '.join(MAGNITUDE_FORMATS))
    for kind, values in convert.items():
        rows = [(n, {'frequency': F[k], 'azimuth': AZ[i], 'elevation': 0., 'polarization': 'HH',
                     'magnitude': f'{values[i, k]:.17g}', 'phase': f'{degrees(field[i, k]):.17g}'})
                for n, (i, k) in enumerate(shuffled(field.shape), 2)]
        back = grid_from_mapped_rows(rows, 'bench.txt', kind)
        record(f'labeled {kind}', back)
        agrees(f'labeled {kind}', back, AZ, [0.], F, ['HH'], field[:, None, :, None])
    refused('a negative labeled amplitude', lambda: grid_from_mapped_rows(
        [(2, {**rows[0][1], 'magnitude': '-1'})], 'bench.txt', 'RCS amplitude (sqrt(m²))'))

# --- vendor and range formats ------------------------------------------------
with p.step('CST tables'):
    field = point_targets(AZ, EL, F, POLS)
    turned = np.where(AZ < 0, AZ + 360, AZ)             # 190 and 300 degrees must come back as -170 and -60
    FILES['cst_data'] = write_table('flat.cst_data', ['Elevation(deg),Azimuth(deg),Frequency(MHz),Polarity,'
                                                'Magnitude(dBsm),Phase(deg),IQ'], [
        (EL[j], turned[i], F[k] * 1e3, POLS[l], db(field[i, j, k, l]), degrees(field[i, j, k, l]),
         f'{field[i, j, k, l].real:.17g}{field[i, j, k, l].imag:+.17g}i') for i, j, k, l in shuffled(field.shape)])
    back = load_dataset(FILES['cst_data'])
    record('CST flat table', back)
    agrees('CST flat table', back, AZ, EL, F, POLS, field)
    refused('a CST row whose I/Q contradicts its level', lambda: load_dataset(write_table(
        'iq.cst_data', ['Elevation(deg),Azimuth(deg),Frequency(MHz),Polarity,Magnitude(dBsm),Phase(deg),IQ'],
        [(0., 0., 9., 'VV', 3., 0., '1+0i')])))
    # Wide form: theta is measured from the top, and "Phi-Theta" is received phi, transmitted theta (HV).
    pairs = {'Theta-Theta': 'VV', 'Phi-Theta': 'HV', 'Theta-Phi': 'VH', 'Phi-Phi': 'HH'}
    FILES['CST wide'] = write_table('wide.csv', [
        'exported by CST', ','.join(['Frequency(Hz)', 'Theta(deg)', 'Phi(deg)'] + [f'RCS {n}(dBsm)' for n in pairs]
                                    + [f'Phase {n}(deg)' for n in pairs])], [
        (F[k] * 1e9, 90 - EL[j], turned[i], *(db(field[i, j, k, POLS.index(c)]) for c in pairs.values()),
         *(degrees(field[i, j, k, POLS.index(c)]) for c in pairs.values())) for i, j, k in shuffled(field.shape[:3])])
    back = load_dataset(FILES['CST wide'])
    record('CST wide table', back)
    agrees('CST wide table', back, AZ, EL, F, list(pairs.values()), field)
    rows = [(90 - EL[j], turned[i], 10 * np.log10(abs(field[i, j, 2, 0]) ** 2 + abs(field[i, j, 2, 1]) ** 2),
             db(field[i, j, 2, 0]), degrees(field[i, j, 2, 0]), db(field[i, j, 2, 1]), degrees(field[i, j, 2, 1]), 0.)
            for i, j in shuffled(field.shape[:2])]
    columns = 'theta(deg) phi(deg) abs(rcs)(dbm^2) abs(theta)(dbm^2) phase(theta)(deg) abs(phi)(dbm^2) phase(phi)(deg)'
    FILES['CST cut'] = write_table('cut_f=10GHz.txt', [columns + ' ax.ratio(db)'], rows, ' ')
    back = load_dataset(FILES['CST cut'])
    record('CST text cut', back)
    p.check('CST text cut: total has unknown phase', np.isnan(back.phase[..., 2]).all())
    near('CST text cut: received components', back.rcs[:, :, 0, :2], field[:, :, 2, :2])
    near('CST text cut: total power', back.power[:, :, 0, 2], (np.abs(field[:, :, 2, :2]) ** 2).sum(-1))
    back = RcsGrid.load_theta_phi_txt(FILES['CST cut'], incident_polarization='V')
    p.text('CST text cut with vertical transmission', ' '.join(back.polarizations))
    refused('a CST text cut without a frequency', lambda: load_dataset(write_table(
        'cut.txt', [columns], [row[:7] for row in rows], ' ')))

with p.step('SENTRi tables'):
    theta, half = np.array([60., 90., 110.]), np.array([0., 45., 180.])
    layouts = {
        'compact': ('freq_MHz,theta_deg,phi_deg,rcs_pp_dBsm,efield_phase_pp_deg,rcs_tt_dBsm,efield_phase_tt_deg,'
                    'rcs_pt_dBsm,efield_phase_pt_deg,rcs_tp_dBsm,efield_phase_tp_deg', None, 1e3, AZ),
        'scattered first': ('Frequency,Theta,Phi,RCS PhiScat PhiInc,Phase Phi Phi,RCS ThetaScat ThetaInc,'
                            'Phase Theta Theta,RCS PhiScat ThetaInc,Phase Phi Theta,RCS ThetaScat PhiInc,'
                            'Phase Theta Phi', 'Hz,deg,deg' + ',dBsm,deg' * 4, 1e9, half),
        'incident first': ('Frequency,Theta,Phi,RCS PhiInc PhiScat,Phase PhiInc PhiScat,RCS ThetaInc ThetaScat,'
                           'Phase ThetaInc ThetaScat,RCS ThetaInc PhiScat,Phase ThetaInc PhiScat,'
                           'RCS PhiInc ThetaScat,Phase PhiInc ThetaScat', None, 1e9, AZ)}
    columns = [POLS.index(c) for c in ('HH', 'VV', 'HV', 'VH')]     # HV is received phi, transmitted theta
    for layout, (header, units, scale, phi) in layouts.items():
        field = point_targets(phi, 90 - theta, F, POLS)
        rows = [(F[k] * scale, theta[j], phi[i], *(x for c in columns for x in (db(field[i, j, k, c]),
                                                                                degrees(field[i, j, k, c]))))
                for i, j, k in shuffled(field.shape[:3])]
        FILES[f'SENTRi {layout}'] = path = write_table(f'sentri {layout}.csv', [header, units][:1 + bool(units)], rows)
        back = load_dataset(path)
        record(f'SENTRi {layout}', back)
        agrees(f'SENTRi {layout}', back, phi, theta, F, POLS, field)
    # A full turn repeats 0 at 360; the later reading is the one kept.
    turn = [(F[0] * 1e9, 90., angle, *(x for c in range(4) for x in (level, 10.)))
            for angle, level in ((0., 1.), (90., 2.), (180., 3.), (270., 4.), (360., 5.))]
    back = load_dataset(write_table('sentri turn.csv', [layouts['incident first'][0]], turn))
    record('SENTRi full turn', back)
    near('SENTRi full turn keeps the 360 degree reading', db(back.rcs[:, 0, 0, 0]), [3., 4., 5., 2.])
    refused('a SENTRi table with polar angles above 180', lambda: load_dataset(write_table(
        'sentri wrong.csv', [layouts['compact'][0]], [(9., 190., *rows[0][2:])])))
    refused('a SENTRi table with a wrong units row', lambda: load_dataset(write_table(
        'sentri unit.csv', [layouts['scattered first'][0], 'GHz,deg,deg' + ',dBsm,deg' * 4], rows)))

with p.step('OUT tables'):
    field = point_targets(AZ, [0.], F, ['HH'])[:, 0, :, 0]
    width = 10 * np.log10(2 * np.pi * F * 1e9 / C)              # dBke is the width times the wavenumber
    rows = [(F[k], AZ[i], db(field[i, k]) + width[k], degrees(field[i, k])) for i, k in shuffled(field.shape)]
    FILES['OUT'] = write_table('sweep_HH.out', ['# frequency_ghz azimuth_deg rcs_dbke phase_deg'], rows, ' ')
    back = load_dataset(FILES['OUT'])
    record('OUT table', back)
    agrees('OUT table', back, AZ, [0.], F, ['HH'], field[:, None, :, None])
    back = load_dataset(write_table('sweep.out', ['# polarization: "VV"'], [
        (9., 0., '-Inf', 'NaN'), (9., 5., 3., 'NaN'), (9., 10., 3., 90.)], ' '))
    record('OUT table with gaps', back)
    phase = back.phase[:, 0, 0, 0]
    p.check('OUT table keeps zero width and unknown phase',
            back.power[0, 0, 0, 0] == 0 and np.isnan(phase[1]) and abs(phase[2] - np.pi / 2) < 1e-12)
    refused('an OUT table with three columns', lambda: load_dataset(write_table('three.out', [], [(9., 0., 1.)], ' ')))
    refused('an OUT table with conflicting repeats', lambda: load_dataset(write_table(
        'twice.out', [], [(9., 0., 1., 0.), (9., 0., 2., 0.)], ' ')))

with p.step('Pioneer files'):
    turn, f = np.arange(-170., 191., 20.), np.array([8., 9., 10., 11.5])
    field = point_targets(turn[:-1], [12.], f, ['HV'])[:, 0, :, 0]
    closed = np.vstack([field, 7 * field[:1]])                   # the closing look disagrees: the opening one counts
    FILES['Pioneer'] = pio_file('turn.pio', turn, f, closed, Polarity='HV', Elevation='12')
    back = load_dataset(FILES['Pioneer'])
    record('Pioneer full turn', back)
    agrees('Pioneer full turn', back, turn[:-1], [12.], f, ['HV'], field[:, None, :, None], 1e-7)
    # Radians, descending megahertz, big-endian doubles, polarization and elevation in the footer.
    sweep = turn[3:9]
    FILES['Pioneer range'] = pio_file(
        'range.cmplx_di', np.radians(sweep), f[::-1] * 1e3, field[3:9, ::-1], '>c16',
        b'polarity=HV\nelevation=0.2\nelevationunits=rad\nlog=gated\n', XUnits='rad', YUnits='MHz',
        Precision='Double', Order='Big Endian')
    back = load_dataset(FILES['Pioneer range'])
    record('Pioneer range file', back)
    agrees('Pioneer range file', back, sweep, np.degrees([.2]), f, ['HV'], field[3:9, None, :, None])
    # Position given by start and step only, and real samples.
    level = np.abs(field[3:9, :3])
    back = load_dataset(pio_file('real_VV.pio', sweep, f[:3], level, '<f4', Type='Real', XName='position', XVals=None,
                                 YVals=None, XStart='-110', XStep='20', YStart='8', YStop='10'))
    agrees('Pioneer real samples', back, sweep, [0.], f[:3], ['VV'], level[:, None, :, None] + 0j, 1e-7)
    refused('a cut Pioneer file', lambda: load_dataset(pio_file('cut.pio', turn, f, closed[:-1])))
    refused('a Pioneer file without angle units', lambda: load_dataset(
        pio_file('unit.pio', turn, f, closed, XUnits=None)))
    refused('a Pioneer file in another precision', lambda: load_dataset(
        pio_file('half.pio', turn, f, closed, Precision='Half')))
    grid = dataset(turn[:-1], [12.], f, ['HV'], units={'elevation': 'deg'}, history='σ of 90° cut')
    for precision, exact in (('single', 1e-7), ('double', 0)):
        path = grid.save_pio(at(f'saved {precision}'), precision=precision)
        head = pathlib.Path(path).read_bytes().split(b'Offset=')[0].decode()
        p.text(f'Pioneer export, {precision}: header', head)
        back = load_dataset(path)
        agrees(f'Pioneer export, {precision}, loads back', back, turn[:-1], [12.], f, ['HV'], grid.rcs, exact)
    refused('a Pioneer export without phase', lambda: power_only.save_pio(at('no.pio'), el_idx=0))
    # Two habits of main that differ from its PTM export, recorded as they are: data declared exp(-jwt) are written
    # without conjugation or a warning, and a sample of zero power and unknown phase stops the export.
    minus = dataset(turn[:-1], [12.], f, ['HV'], field=grid.rcs.conj(), extra={'time_convention': 'exp(-jwt)'})
    back = load_dataset(minus.save_pio(at('minus.pio'), precision='double'))
    p.text('Pioneer export of exp(-jwt) data', 'conjugated' if misfit(back.rcs, grid.rcs) < 1e-9 else
           'written unchanged' if misfit(back.rcs, minus.rcs) < 1e-9 else 'something else')
    null = RcsGrid(turn[:-1], [12.], f, ['HV'], rcs_power=0 * grid.power, units=UNITS)
    try:
        p.text('Pioneer export of zero power', load_dataset(null.save_pio(at('null.pio'))).rcs[0, 0, 0, 0])
    except ValueError as error:
        p.text('Pioneer export of zero power', error)
    refused('a Pioneer export of a 2-D width', lambda: dataset(turn[:-1], [0.], f, ['VV'], units={
        'rcs_linear_quantity': 'sigma_2d', 'rcs_log_unit': 'dBke'}).save_pio(at('no.pio')))

with p.step('PTM files'):
    f = np.linspace(8, 12, 41)
    looks = np.arange(150., 211., 10.)                           # crosses 180 and must come back sorted
    wrapped = np.sort((looks + 180) % 360 - 180)
    field = point_targets(looks, [12.5], f, ['HH'])[:, 0, :, 0]
    truth = point_targets(wrapped, [12.5], f, ['HH'])
    for order, name in (('<', 'PTM'), ('>', 'PTM big-endian')):
        FILES[name] = ptm_file(f'{name}.ptm', 150., 10., f, field, order)
        back = load_dataset(FILES[name])
        record(name, back)
        agrees(name, back, wrapped, [12.5], f, ['HH'], truth, 1e-7)
        p.text(f'{name}: header', ' '.join(f'{k}={back.extra[k]}' for k in sorted(back.extra) if k.startswith('ptm_')))
    path = back.save_ptm(at('saved'))
    agrees('PTM export loads back', load_dataset(path), wrapped, [12.5], f, ['HH'], truth, 1e-7)
    saved = pathlib.Path(path).read_bytes()
    head = saved[:291]
    p.text('PTM export: header', f"{struct.unpack('<9i', head[:36])} {head[72:220].decode()} {head[224:274].decode()}")
    p.value('PTM export: header numbers', struct.unpack('<9f', head[36:72]))
    # exp(-jwt) data are conjugated, because a PTM file cannot say which sign it uses.
    minus = dataset(wrapped, [12.5], f, ['HH'], field=truth.conj(), extra={'time_convention': 'exp(-jwt)'})
    agrees('PTM export of exp(-jwt) data', load_dataset(minus.save_ptm(at('minus.ptm'))),
           wrapped, [12.5], f, ['HH'], truth, 1e-7)
    refused('a cut PTM file', lambda: (p.work / 'cut.ptm').write_bytes(saved[:-100])
            and load_dataset(at('cut.ptm')))
    refused('a PTM export of a short sweep', lambda: dataset(wrapped, [0.], f[:20], ['HH']).save_ptm(at('no.ptm')))
    refused('a PTM export of uneven frequencies', lambda: dataset(wrapped, [0.], f ** 2, ['HH']).save_ptm(
        at('no.ptm')))

with p.step('Xpatch files'):
    az, el = np.array([-90., 10.5, 180.]), np.array([0., 7.25])
    even, uneven = np.array([8., 9., 10., 11.]), np.array([10., 8., 8.5])
    for name, f, options in (('Xpatch', even, {}),
                             ('Xpatch with listed frequencies', uneven, {'listed': True, 'slots': 1})):
        field = point_targets(az, el, f, POLS)
        FILES[name] = ss_file(f'{name}.ss', az, el, f, field, scan=(-180., 180., 5), **options)
        back = load_dataset(FILES[name])
        record(name, back)
        rank = np.argsort(f)
        agrees(name, back, az, el, f[rank], POLS, field[:, :, rank], 1e-7)
    # Bistatic: the source stays put, so the receiver supplies the angles.
    field = point_targets(az, el, even, POLS)
    FILES['Xpatch bistatic'] = ss_file('bistatic.ss', az, el, even, field, incident=(30., 5.))
    back = load_dataset(FILES['Xpatch bistatic'])
    record('Xpatch bistatic', back)
    agrees('Xpatch bistatic', back, az, el, even, POLS, field, 1e-7)
    p.value('Xpatch bistatic: source direction', [back.extra['fixed_incident_azimuth_deg'],
                                                  back.extra['fixed_incident_elevation_deg']])
    # A scan declared as 90 to 180 whose last look is written as -180 is put back at +180.
    back = load_dataset(ss_file('seam.ss', [90., -180.], [0.], even, field[:2, :1], scan=(90., 180., 1)))
    near('Xpatch seam look returns to +180', back.azimuths, [90., 180.])
    raw = pathlib.Path(FILES['Xpatch']).read_bytes()
    refused('a cut Xpatch file', lambda: (p.work / 'cut.ss').write_bytes(raw[:-40]) and load_dataset(at('cut.ss')))
    refused('an Xpatch file with repeated looks', lambda: load_dataset(
        ss_file('twice.ss', [5., 5.], [0.], even, field[:2, :1])))

# --- disk storage, folders and single values ---------------------------------
with p.step('disk storage'):
    differ = []
    for name, path in FILES.items():
        memory, disk = load_dataset(path), load_dataset(path, storage='disk')
        same = all(np.array_equal(getattr(memory, part), getattr(disk, part), equal_nan=True)
                   for part in ('azimuths', 'elevations', 'frequencies', 'power', 'rcs'))
        if not same or list(memory.polarizations) != list(disk.polarizations) or memory.units != disk.units:
            differ.append(name)
    p.check('every format gives the same dataset on disk as in memory', not differ, ', '.join(differ))
    p.value('formats loaded to disk', len(FILES))
    p.text('supported extensions', ' '.join(loaders.SUPPORTED_EXTENSIONS))
    (p.work / 'notes.docx').write_text('not a dataset')
    refused('a file of another kind', lambda: load_dataset(at('notes.docx')))

with p.step('folders'):
    folder = p.work / 'folder'
    folder.mkdir()
    field = point_targets(AZ, EL, F)
    left, right = dataset(AZ[:3], field=field[:3]), dataset(AZ[2:], field=field[2:])
    save_dataset_batch([(left, folder / 'left.grim')])
    write_flat_csv(right, str(folder / 'right.csv'), include_phase=True)
    (folder / 'readme.md').write_text('not a dataset')
    joined = load_folder(str(folder))
    record('folder joined', joined)
    agrees('folder joined', joined, AZ, EL, F, ['VV', 'HH'], field)
    total = load_folder(str(folder), operation='stitch', stitch_policy='power-mean', workers=2)
    near('folder merged by power', total.power, np.abs(field) ** 2)
    refused('a folder without datasets', lambda: load_folder(str(folder), pattern='*.pio'))
    refused('two datasets saved to one file', lambda: save_dataset_batch([
        (left, folder / 'same.grim'), (right, folder / 'SAME.grim')]))
    p.check('a refused batch writes nothing', sorted(x.name for x in folder.iterdir())
            == ['left.grim', 'readme.md', 'right.csv'])

with p.step('single values'):
    grid, look = dataset(), (3, 0, 1, 1)
    level = db(grid.rcs[look])
    width = level + 10 * np.log10(2 * np.pi * 3.1e9 / C)
    near('field at one look', grid.get_by_value(45, -20, 3.1, 'hh'), point_targets(AZ, EL, F)[look])
    near('dBsm at one look', [grid.get_dbsm_by_value(45, -20, 3.1, 'HH'), grid.get_dbsm(*look)], [level, level])
    near('dBke at one look', [grid.get_dbke_by_value(45, -20, 3.1, 'HH'), grid.get_dbke(*look)], [width, width])
    near('dBke of a field sample', grid.rcs_to_dbke(grid.rcs[look], 3.1), width)
    near('dBke back to width', grid.dbke_to_linear(width, 3.1), abs(grid.rcs[look]) ** 2)
    p.value('levels at one look, dBsm and dBke', [grid.get_dbsm(*look), grid.get_dbke(*look)])
    refused('a look that was not measured', lambda: grid.get_by_value(46, -20, 3.1, 'HH'))
    refused('a field of another shape', lambda: dataset(field=np.ones((2, 2, 2, 2))))
    refused('an infinite angle', lambda: dataset([*AZ[:4], np.inf], field=grid.rcs))

with p.step('audit'):
    turn, f = np.arange(0., 361., 45.), np.array([8., 9., 10.5])
    field = point_targets(turn, [0.], f)
    field[-1] *= 2                                                # the closing look contradicts the opening one
    field[3, 0, 1] = np.nan
    for name, grid in (('sound', dataset()), ('flawed', dataset(turn, [0.], f, field=field))):
        report = grid.audit()
        p.text(f'audit of a {name} dataset', '\n'.join([report['status'], *(
            f"{kind} {item['code']}: {item['message']}" for kind in ('errors', 'warnings', 'info')
            for item in report[kind])]))

# --- operations on datasets --------------------------------------------------
with p.step('adding, subtracting and dividing'):
    one, two = point_targets(AZ, EL, F), .7j * point_targets(AZ + 3, EL + 1, F)
    one[0, 0, 0, 0], two[2, 1, 1, 1] = np.nan, 0
    a, b, c = (dataset(field=x) for x in (one, two, one[::-1]))
    ratio = np.divide(one, two, out=np.full_like(one, np.nan), where=two != 0)      # no level against zero power
    done = {
        'coherent sum': (a.coherent_add(b), one + two),
        'coherent sum of three': (a.coherent_add_many(b, c), one + two + one[::-1]),
        'coherent difference': (a.coherent_subtract(b), one - two),
        'power sum': (a.incoherent_add(b), np.abs(one) ** 2 + np.abs(two) ** 2),
        'power sum of three': (a.incoherent_add_many(b, c),
                               np.abs(one) ** 2 + np.abs(two) ** 2 + np.abs(one[::-1]) ** 2),
        'power sum of three, by name': (combine_datasets([a, b, c], 'incoherent-add'),
                                        np.abs(one) ** 2 + np.abs(two) ** 2 + np.abs(one[::-1]) ** 2),
        'power difference': (a.incoherent_add(b).incoherent_subtract(b), np.abs(one) ** 2),
        'level difference': (a.arithmetic_db_subtract(b), np.abs(ratio) ** 2),
        'complex ratio': (ops.coherent_divide(a, b), ratio),
        'offset of 3 dB': (ops.offset_db(a, 3.), one * 10 ** (3 / 20)),
        'phase flipped': (ops.flip_phase(a), one.conj()),
        'copy': (ops.duplicate_dataset(a), one)}
    for name, (grid, truth) in done.items():
        record(name, grid)
        agrees(name, grid, AZ, EL, F, ['VV', 'HH'], truth)
    p.check('a power sum has no phase', done['power sum'][0].phase_coverage() == 'none')
    p.check('a dataset minus itself is zero', not np.nanmax(a.coherent_subtract(a).power))
    copy = done['copy'][0]
    copy.set_complex((0, 0, 0, 0), 5.), copy.set_power_phase((1, 0, 0, 0), power=4., phase=np.pi / 2)
    near('samples edited one by one', copy.rcs[:2, 0, 0, 0], [5, 2j])
    p.check('editing a copy leaves the original alone', np.array_equal(a.rcs, one, equal_nan=True))

    guided = a.support_referenced_difference(b, target_label='model on pylon', support_label='pylon')
    agrees('support removed', guided, AZ, EL, F, ['VV', 'HH'], one - two)
    quality = json.loads(str(guided.extra['support_reference_difference_json']))['qa']
    both = np.isfinite(one)
    energy = [np.sum(np.abs(x[both]) ** 2) for x in (one, two, one - two)]
    overlap = np.vdot(two[both], one[both])
    near('support removed: quality figures', [quality[figure] for figure in (
        'post_to_pre_energy_db', 'reference_to_pre_energy_db', 'complex_coherence', 'complex_coherence_phase_deg',
        'common_finite_sample_count')], [
        10 * np.log10(energy[2] / energy[0]), 10 * np.log10(energy[1] / energy[0]),
        abs(overlap) / np.sqrt(energy[0] * energy[1]), degrees(overlap), both.sum()])

    refused('adding datasets on different angles', lambda: a.coherent_add(dataset(AZ + 1, field=two)))
    refused('adding dBsm to dBke', lambda: a.incoherent_add(dataset(field=two, units={
        'rcs_linear_quantity': 'sigma_2d', 'rcs_log_unit': 'dBke'})))
    refused('adding opposite time conventions', lambda: dataset(extra={'time_convention': 'exp(+jwt)'}).coherent_add(
        dataset(extra={'time_convention': 'exp(-jwt)'})))
    refused('adding fields of unknown phase', lambda: a.coherent_add(a.incoherent_add(b)))
    refused('a power difference below zero', lambda: b.incoherent_subtract(a))

with p.step('moving and relabeling axes'):
    az, f = np.arange(-30., 31., 10.), np.array([8., 8.5, 9.])
    field = point_targets(az, EL, f)
    grid = dataset(az, EL, f)
    done = {
        'shifted': (ops.shift_dataset(grid, azimuth_degrees=5., elevation_degrees=-2.5, phase_degrees=90.),
                    az + 5, EL - 2.5, f, field * 1j),
        'mirrored about 10 degrees': (grid.mirror_about_azimuth(10.), 20 - az[::-1], EL, f, field[::-1]),
        'elevation and azimuth swapped': (grid.swap_elevation_azimuth(), EL, az, f, field.transpose(1, 0, 2, 3)),
        'radians and hertz': (grid.convert_axis_units(azimuth='rad', elevation='rad', frequency='Hz'),
                              np.radians(az), np.radians(EL), f * 1e9, field),
        'azimuth rounded to tens': (ops.shift_dataset(grid, azimuth_degrees=3.4).round_azimuths(-1), az, EL, f, field),
        'elevation rounded': (ops.shift_dataset(grid, elevation_degrees=.3).round_elevations(0), az, EL, f, field),
        'frequency rounded': (dataset(az, EL, f + .02, field=field).round_frequencies(1), az, EL, f, field)}
    for name, (moved, *truth) in done.items():
        record(name, moved)
        agrees(name, moved, *truth[:3], ['VV', 'HH'], truth[3])
    back = done['radians and hertz'][0].convert_axis_units()
    agrees('radians and hertz, converted back', back, az, EL, f, ['VV', 'HH'], field)
    p.text('shifted in radians: labels', json.dumps(ops.shift_dataset(
        done['radians and hertz'][0], azimuth_degrees=5.).units, sort_keys=True))
    near('shifted by degrees while stored in radians', ops.shift_dataset(
        done['radians and hertz'][0], azimuth_degrees=5.).azimuths, np.radians(az + 5))
    near('mirrored by degrees while stored in radians', done['radians and hertz'][0].mirror_about_azimuth(10.).azimuths,
         np.radians(20 - az[::-1]))
    positive = grid.wrap_phase('0_360')
    p.value('phase from 0 to 360 degrees', np.degrees(positive.phase))
    near('phase from 0 to 360 degrees', np.degrees(positive.phase), degrees(field) % 360)
    near('phase from -180 to 180 degrees', np.degrees(ops.wrap_phase(positive, '-180_180').phase), degrees(field))
    # Relabeling the look at -10 as 25 degrees moves its samples along the sorted axis.
    agrees('one azimuth edited', grid.edit_axis_value('azimuth', 2, 25.), [-30, -20, 0, 10, 20, 25, 30], EL, f,
           ['VV', 'HH'], field[[0, 1, 3, 4, 5, 2, 6]])
    p.text('one channel renamed', ' '.join(grid.edit_axis_value('polarization', 1, 'hv').polarizations))
    # A raw 2-D solver field carries its frequency in its level; a corrected label must not change the width.
    raw = load_dataset(FILES['raw sigma_2d'])
    near('one frequency edited on a raw 2-D solver field', raw.edit_axis_value('frequency', 0, 2.5).power, raw.power)
    refused('an azimuth edited onto its neighbour', lambda: grid.edit_axis_value('azimuth', 2, 0.))
    refused('angles rounded onto each other', lambda: grid.round_azimuths(-2))

with p.step('wrapping azimuth'):
    turn = np.arange(0., 361., 30.)
    field = point_targets(turn, [0.], F)
    field[-1] *= 1.5                                              # 360 contradicts 0; the first reading counts
    wrapped, report = dataset(turn, [0.], F, field=field).wrap_azimuth('-180_180', return_report=True)
    order = np.argsort((turn[:-1] + 180) % 360 - 180)
    record('azimuth wrapped to +-180', wrapped)
    agrees('azimuth wrapped to +-180', wrapped, np.arange(-180., 180., 30.), [0.], F, ['VV', 'HH'], field[:-1][order])
    p.value('azimuth wrapped to +-180: contradicting looks', report['conflicting_coordinate_count'])
    back = wrapped.wrap_azimuth('0_360')
    agrees('azimuth wrapped to 0-360', back, turn[:-1], [0.], F, ['VV', 'HH'], field[:-1])
    refused('a contradicting seam when told to stop', lambda: dataset(turn, [0.], F, field=field).wrap_azimuth(
        '-180_180', seam_conflict='error'))
    # Looks beyond one turn, and the same wrap for angles stored in radians.
    late = dataset(np.radians(turn[:-1] + 350.), [0.], F, field=field[:-1], units={'azimuth': 'rad'})
    near('looks past 360 wrapped in radians', late.wrap_azimuth('0_360').azimuths,
         np.radians(np.sort((turn[:-1] + 350) % 360)))

with p.step('sectors across the azimuth seam'):
    # Which looks a sector holds, and whether 0 and 360 count as one direction, are rules of GRIM. No closed form can
    # judge them, so the choice is recorded: without a closing look, with an equal one and with one reading 6 dB more.
    circle = np.arange(0., 361., 10.)
    field = point_targets(circle, [0.], F)
    louder = np.concatenate([field[:-1], 2 * field[-1:]])
    for kind, grid in (('open', dataset(circle[:-1], [0.], F, field=field[:-1])),
                       ('closed', dataset(circle, [0.], F, field=field)),
                       ('contradicting', dataset(circle, [0.], F, field=louder))):
        for low, high, stride in ((350, 10, 1), (-10, 10, 1), (0, 10, 1), (0, 360, 1), (330, 30, 2)):
            p.value(f'{kind} turn cropped from {low} to {high}, every {stride}: looks',
                    ops.crop_dataset(grid, azimuth_range=(low, high), azimuth_stride=stride).azimuths)
        for low, high in ((350, 10), (-10, 10), (0, 10)):
            box, = box_specs([{'name': 'front', 'azimuth_band': [low, high], 'frequency_band': [2e9, 10e9]}])
            result = band_statistics_dataset(grid, statistic='mean', axes=('azimuth',), **box)
            p.value(f'{kind} turn, box from {low} to {high}: looks', result.azimuths)
            p.value(f'{kind} turn, box from {low} to {high}: mean power', result.power[0])
        p.value(f'{kind} turn, box from 0 to 10 by stored angle: looks', band_statistics_dataset(
            grid, azimuth_band=(0, 10), azimuth_modular=False).azimuths)
        for statistic in ('mean', 'median', 'max'):
            p.value(f'{kind} turn: {statistic} power over azimuth', grid.statistics_dataset(statistic, 'azimuth').power)

with p.step('cropping, aligning and regridding'):
    az, f = np.arange(-30., 31., 10.), np.array([8., 8.1, 8.2, 8.4])
    field = point_targets(az, EL, f)
    grid = dataset(az, EL, f)
    cut = ops.crop_dataset(grid, azimuth_range=(-20, 25), azimuth_stride=2, elevations=[0.], frequencies=[8.1, 8.4],
                           polarizations=['HH'])
    record('cropped', cut)
    agrees('cropped', cut, az[1:6:2], [0.], f[[1, 3]], ['HH'], field[1:6:2, 1:2][:, :, [1, 3], 1:])
    refused('a crop that keeps nothing', lambda: ops.crop_dataset(grid, azimuth_range=(31, 39)))

    other = dataset(az[::2] + 1e-8, EL[:2], f[1:], field=point_targets(az[::2], EL[:2], f[1:]))
    same = grid.align_to(other, mode='intersect')
    record('aligned on shared looks', same)
    agrees('aligned on shared looks', same, other.azimuths, EL[:2], f[1:], ['VV', 'HH'], field[::2, :2, 1:])
    middle = (az[1:] + az[:-1]) / 2
    between = grid.align_to(dataset(middle, EL, f), mode='interp')
    record('aligned by interpolation', between)
    agrees('aligned by interpolation', between, middle, EL, f, ['VV', 'HH'], (field[1:] + field[:-1]) / 2)
    refused('exact alignment of different looks', lambda: grid.align_to(other))
    refused('alignment beyond the measured looks', lambda: grid.align_to(dataset(az + 1, EL, f), mode='interp'))

    # Interpolation is linear in I and Q, a missing look only blanks its neighbours, a wide gap can be left open.
    holed = field.copy()
    holed[2] = np.nan
    fine = np.arange(-30., 31., 5.)
    truth = np.empty((13, *field.shape[1:]), complex)
    truth[::2], truth[1::2] = holed, (holed[1:] + holed[:-1]) / 2
    result = ops.regrid_axis(dataset(az, EL, f, field=holed), 'azimuth', start=-30., stop=30., step=5.)
    record('azimuth regridded', result)
    agrees('azimuth regridded', result, fine, EL, f, ['VV', 'HH'], truth)
    support = json.loads(str(result.extra['regrid_support_json']))
    p.value('azimuth regridded: measured and interpolated looks', [
        support['measured_coordinate_count'], support['interpolated_coordinate_count']])
    p.value('azimuth regridded: predicted midpoint loss in dB', support['predicted_worst_midpoint_loss_db'])
    wide = ops.regrid_axis(grid, 'frequency', values=[8.05, 8.2, 8.3], max_gap=.15)
    agrees('frequency gap left open', wide, az, EL, [8.05, 8.2, 8.3], ['VV', 'HH'], np.stack([
        (field[:, :, 0] + field[:, :, 1]) / 2, field[:, :, 2], np.full_like(field[:, :, 0], np.nan)], 2))
    kept = ops.regrid_axis(grid, 'elevation', values=[-20., -5., 0.], support='measured-only')
    agrees('only measured elevations kept', kept, az, [-20., -5., 0.], f, ['VV', 'HH'], np.stack([
        field[:, 0], np.full_like(field[:, 0], np.nan), field[:, 1]], 1))
    level = grid.incoherent_add(grid)
    agrees('power regridded without phase', ops.regrid_axis(level, 'azimuth', values=middle),
           middle, EL, f, ['VV', 'HH'], np.abs(field[1:]) ** 2 + np.abs(field[:-1]) ** 2)
    refused('a regrid beyond the measured looks', lambda: ops.regrid_axis(grid, 'azimuth', values=[0., 40.]))
    refused('a regrid of looks stored backwards', lambda: ops.regrid_axis(backwards, 'azimuth', values=[0., 10.]))

with p.step('decimation'):
    az, f = np.arange(-60., 61., 5.), np.linspace(8, 10, 9)      # 25 looks leave one over when taken in fours
    field = point_targets(az, [0.], f)
    field[5, 0, 3, 0] = np.nan
    grid = dataset(az, [0.], f, field=field)
    for mode, samples in (('coherent', field), ('power', np.abs(field) ** 2)):
        for partial, blocks in (('keep', 7), ('drop', 6)):
            result = ops.decimate_axis(grid, axis='azimuth', factor=4, mode=mode, partial=partial)
            record(f'azimuth decimated, {mode}, {partial}', result)
            agrees(f'azimuth decimated, {mode}, {partial}', result, [az[4 * n:4 * n + 4].mean() for n in range(blocks)],
                   [0.], f, ['VV', 'HH'], np.stack([np.nanmean(samples[4 * n:4 * n + 4], 0) for n in range(blocks)]))
    result = ops.decimate_axis(grid, axis='frequency', factor=3, mode='coherent')
    agrees('frequency decimated', result, az, [0.], f.reshape(3, 3).mean(1), ['VV', 'HH'],
           np.nanmean(field.reshape(25, 1, 3, 3, 2), 3))
    # Opposite fields cancel to exactly zero power, whose phase is unknown.
    flat = dataset([0., 1.], [0.], [9.], ['VV'], field=np.array([1, -1 + 0j]).reshape(2, 1, 1, 1))
    zero = ops.decimate_axis(flat, axis='azimuth', factor=2, mode='coherent')
    p.value('opposite looks averaged: power and phase', [zero.power[0, 0, 0, 0], zero.phase[0, 0, 0, 0]])
    p.check('opposite looks average to zero power', zero.power[0, 0, 0, 0] == 0)
    refused('decimation of uneven looks', lambda: ops.decimate_axis(
        dataset([0., 1., 3.], [0.], f), axis='azimuth', factor=2))

with p.step('sliding median'):
    turn, f = np.arange(-180., 180., 5.), np.array([8., 9.])
    level = np.abs(point_targets(turn, [0.], f)) ** 2
    level[30:33, 0, 1] = np.nan
    grid = RcsGrid(turn, [0.], f, ['VV', 'HH'], rcs_power=level, units=UNITS)

    def median(centers, half, samples, looks, period=None):
        """Median over every window, counting both of its ends, by plain selection."""
        gaps = [np.abs(looks - c) if period is None else np.abs((looks - c + 180) % 360 - 180) for c in centers]
        return np.stack([np.nanmedian(samples[g <= half + 1e-9], 0) for g in gaps])

    result, report = ops.medianize_azimuth(grid, window_degrees=20., slide_degrees=15., return_report=True)
    centers = np.arange(-180., 180., 15.)
    record('sliding median of a full turn', result)
    agrees('sliding median of a full turn', result, centers, [0.], f, ['VV', 'HH'],
           median(centers, 10, level, turn, 360))
    p.check('a full turn is treated as periodic', report['periodic'] is True)
    near('a median window of a whole turn', ops.medianize_azimuth(grid, window_degrees=360., slide_degrees=90.).power,
         np.broadcast_to(np.nanmedian(level, 0), (4, 1, 2, 2)))
    sector = ops.crop_dataset(grid, azimuth_range=(-60, 60))
    result = ops.medianize_azimuth(sector, window_degrees=20., slide_degrees=15.)
    centers = np.arange(-50., 51., 15.)
    record('sliding median of a sector', result)
    agrees('sliding median of a sector', result, centers, [0.], f, ['VV', 'HH'], median(centers, 10, level, turn))
    # 180 repeats -180 with another level: the opening look counts once, or the cut is refused on request.
    closed = RcsGrid([*turn, 180.], [0.], f, ['VV', 'HH'], rcs_power=np.vstack([level, 3 * level[:1]]), units=UNITS)
    result, report = ops.medianize_azimuth(closed, window_degrees=20., slide_degrees=15., return_report=True)
    centers = np.arange(-180., 180., 15.)
    near('sliding median of a closed turn', result.power, median(centers, 10, level, turn, 360))
    p.value('sliding median of a closed turn: contradicting cells', report['discarded_seam_cell_count'])
    refused('a sliding median over a contradicting seam', lambda: ops.medianize_azimuth(
        closed, window_degrees=20., slide_degrees=15., seam_conflict='error'))

with p.step('statistics'):
    az, f = np.arange(-180., 180., 15.), np.array([8., 9., 10.])
    field = point_targets(az, EL, f)
    field[3, 0] = np.nan
    power, level = np.abs(field) ** 2, db(field)
    grid = dataset(az, EL, f, field=field)

    def rank(values, percent):
        """Nearest-rank percentile along the first axis: the smallest sample that covers this share of them."""
        ordered = np.sort(values, 0)                                                # missing samples go last
        place = np.ceil(percent / 100 * np.isfinite(values).sum(0, keepdims=True)).astype(int) - 1
        return np.take_along_axis(ordered, place, 0)

    middle = [np.mean(az)]
    cases = {
        'mean over azimuth': (('mean', 'azimuth'), {}, np.nanmean(power, 0, keepdims=True)),
        'median over azimuth': (('median', 'az'), {}, np.nanmedian(power, 0, keepdims=True)),
        'minimum over azimuth': (('min', 'azimuth'), {}, np.nanmin(power, 0, keepdims=True)),
        'maximum over azimuth': (('max', 'azimuth'), {}, np.nanmax(power, 0, keepdims=True)),
        'standard deviation over azimuth': (('std', 'azimuth'), {}, np.nanstd(power, 0, keepdims=True)),
        '90th percentile, nearest rank': (('p90', 'azimuth'), {}, rank(power, 90)),
        '25th percentile, interpolated': (('percentile', 'azimuth'), {'percentile': 25., 'interpolate': True},
                                          np.nanpercentile(power, 25, axis=0, keepdims=True)),
        'mean of the dBsm levels': (('mean', 'azimuth'), {'domain': 'dbsm'},
                                    10 ** (np.nanmean(level, 0, keepdims=True) / 10)),
        'mean of the field': (('mean', 'azimuth'), {'domain': 'complex'}, np.nanmean(field, 0, keepdims=True)),
        'spread of the field': (('std', 'azimuth'), {'domain': 'complex'}, np.nanmean(
            np.abs(field - np.nanmean(field, 0, keepdims=True)) ** 2, 0, keepdims=True))}
    for name, (args, options, truth) in cases.items():
        result = grid.statistics_dataset(*args, **options)
        record(name, result)
        agrees(name, result, middle, EL, f, ['VV', 'HH'], truth)
    agrees('mean over frequency and channel', grid.statistics_dataset('mean', ('frequency', 'polarization')),
           az, EL, [9.], ['ALL'], power.mean((2, 3), keepdims=True))
    agrees('mean kept on every azimuth', grid.statistics_dataset('mean', 'azimuth', broadcast_reduced=True),
           az, EL, f, ['VV', 'HH'], np.broadcast_to(np.nanmean(power, 0), power.shape))
    # dBke is 10 log10(k width), so a mean level over frequency becomes a width at the middle frequency.
    k = 2 * np.pi * f * 1e9 / C
    wide = dataset(az, EL, f, field=field, units={'rcs_linear_quantity': 'sigma_2d', 'rcs_log_unit': 'dBke'})
    agrees('mean of the dBke levels', wide.statistics_dataset('mean', 'frequency', domain='dbke'), az, EL, [9.],
           ['VV', 'HH'], np.exp(np.log(power * k[:, None]).mean(2, keepdims=True)) / k[1])
    refused('a standard deviation of levels', lambda: grid.statistics_dataset('std', 'azimuth', domain='dbsm'))
    refused('a median of complex values', lambda: grid.statistics_dataset('median', 'azimuth', domain='complex'))

    # Named boxes: the tail box runs from 165 through 180 to -165 degrees.
    boxes = box_specs([{'name': 'nose', 'azimuth_band': [-30, 30], 'frequency_band': [8e9, 9e9]},
                       {'name': 'tail', 'azimuth_band': [165, -165], 'frequency_band': [9e9, 10e9]}])
    for box, looks, tones in zip(boxes, ([10, 11, 12, 13, 14], [0, 1, 23]), ([0, 1], [1, 2])):
        name = f"{box['box_name']} box"
        inside = power[looks][:, :, tones]
        result = band_statistics_dataset(grid, percentile=80., axes=('azimuth', 'frequency'), **box)
        record(name, result)
        joint = rank(inside.transpose(0, 2, 1, 3).reshape(-1, 3, 2), 80)[0]
        agrees(name, result, az[looks], EL, f[tones], ['VV', 'HH'],
               np.broadcast_to(joint[None, :, None], inside.shape))
    p.value('sector without its closing edge', band_statistics_dataset(
        grid, azimuth_band=(165, -165), azimuth_closed=False).azimuths)
    refused('statistics of an empty band', lambda: band_statistics_dataset(grid, azimuth_band=(1, 2)))

with p.step('joining and merging'):
    az = np.arange(0., 100., 10.)
    field = point_targets(az, EL, F)
    first, second = field[:6].copy(), field[4:].copy()
    first[4, 0, 0, 0] = second[1, 1, 1, 1] = np.nan             # each part fills the other's gap
    a, b = dataset(az[:6], field=first), dataset(az[4:], field=second)
    joined = ops.join_datasets(a, b)
    record('joined', joined)
    agrees('joined', joined, az, EL, F, ['VV', 'HH'], field)
    apart = RcsGrid.join_many(dataset(f=F[:2]), dataset(f=F[2:], pols=['HV']))
    truth = np.full((5, 3, 3, 3), np.nan + 0j)
    truth[:, :, :2, :2], truth[:, :, 2:, 2:] = point_targets(AZ, EL, F[:2]), point_targets(AZ, EL, F[2:], ['HV'])
    agrees('joined without a common frequency', apart, AZ, EL, F, ['VV', 'HH', 'HV'], truth)

    other = dataset(az[4:], field=1.2j * second)
    refused('joining contradicting samples', lambda: ops.join_datasets(a, other))
    grown = np.full((2, 10, 3, 3, 2), np.nan + 0j)
    grown[0, :6], grown[1, 4:] = first, 1.2j * second
    both = np.isfinite(grown).all(0)
    latest = np.where(np.isfinite(grown[1]), grown[1], grown[0])
    agrees('joined, last sample wins', RcsGrid.join_many(a, other, overlap='last'), az, EL, F, ['VV', 'HH'], latest)
    merged = {'priority-first': np.where(np.isfinite(grown[0]), grown[0], grown[1]), 'priority-last': latest,
              'power-mean': np.nanmean(np.abs(grown) ** 2, 0), 'coherent-mean': np.nanmean(grown, 0)}
    for policy, truth in merged.items():
        result, report = ops.stitch_datasets(a, other, policy=policy, return_report=True)
        record(f'merged, {policy}', result)
        agrees(f'merged, {policy}', result, az, EL, F, ['VV', 'HH'], truth)
        near(f'merged, {policy}: counts', [report[count] for count in (
            'overlap_count', 'conflict_count', 'single_source_count', 'missing_count')],
            [both.sum(), both.sum(), (~both).sum(), 0])
        if policy == 'power-mean':
            p.check('averaged power loses its phase only where two samples met',
                    np.array_equal(np.isnan(result.phase), both))
    refused('merging power without phase coherently', lambda: ops.stitch_datasets(
        a.incoherent_add(a), a.incoherent_add(a), policy='coherent-mean'))

    left, right = RcsGrid.overlap_many(a, other)
    common = np.where(both[4:6], 1, np.nan)
    record('common part', left)
    agrees('common part of the first', left, az[4:6], EL, F, ['VV', 'HH'], first[4:] * common)
    agrees('common part of the second', right, az[4:6], EL, F, ['VV', 'HH'], 1.2j * second[:2] * common)
    refused('a common part of separate cuts', lambda: RcsGrid.overlap_many(a, dataset(AZ - 1)))

with p.step('range calibration'):
    # A radar with an unknown gain measures the model and, 0.35 m farther away, a standard of known response.
    f, further = np.linspace(8, 10, 5), .35
    model, standard = point_targets(AZ, EL, f), 2 - .5j * point_targets(AZ + 1, EL, f)
    radar = 3e-3 * point_targets(AZ + 7, EL, f) + .02j
    delay = np.exp(-4j * np.pi * f * 1e9 * further / C)[:, None]
    measured = radar * standard * delay
    measured[1, 1, 1, 1] = 0                                            # no calibration signal: no result there
    truth = model.copy()
    truth[1, 1, 1, 1] = np.nan
    parts = [dataset(f=f, field=x) for x in (radar * model, measured, standard)]
    result = parts[0].range_calibrate(*parts[1:], further, measured_label='sphere run', exact_label='Mie sphere')
    record('calibrated', result)
    agrees('calibrated', result, AZ, EL, f, ['VV', 'HH'], truth)
    gain = json.loads(str(result.extra['range_calibration_json']))['correction_gain_db']
    levels = db(1 / radar)[np.isfinite(truth)]
    near('calibrated: correction gain in dB', [gain['minimum'], gain['median'], gain['maximum']],
         [levels.min(), np.median(levels), levels.max()])
    for figure in ('zero_measured_denominator_bin_count', 'over_limit_correction_bin_count', 'masked_output_bin_count'):
        p.value(f'calibrated: {figure}', gain[figure])
    limit = np.sort(levels)[-10] - 1e-6                                 # the ten weakest calibration samples are cut
    result = parts[0].range_calibrate(*parts[1:], further, maximum_correction_gain_db=limit)
    p.check('a gain limit cuts the ten weakest calibration samples', np.isnan(result.power).sum() == 11)
    # One calibration look serves every angle only when that is stated.
    single = [ops.crop_dataset(part, azimuths=AZ[:1], elevations=EL[:1]) for part in parts[1:]]
    same = dataset(f=f, field=radar[:1, :1] * model)
    refused('one calibration look for all angles', lambda: same.range_calibrate(*single, further))
    agrees('calibrated from one look', same.range_calibrate(*single, further, allow_singleton_angular_broadcast=True),
           AZ, EL, f, ['VV', 'HH'], model)
    refused('calibration at other frequencies', lambda: dataset().range_calibrate(*parts[1:], further))

with p.step('angle conventions'):
    # SENTRi counts theta from the top and phi past 180; GRIM's elevation is 90 - theta.
    theta, phi = np.array([55., 90., 110.]), np.array([-170., 0., 45., 200.])
    polar = dataset(phi, theta, F, field=point_targets(phi, 90 - theta, F))
    turned, tilts = np.array([0., 45., 190., 200.]), np.array([-20., 0., 35.])
    result = polar.convert_sentri_elevation_to_grim()
    record('SENTRi angles converted', result)
    agrees('SENTRi angles converted', result, turned, tilts, F, ['VV', 'HH'], point_targets(turned, tilts, F))
    refused('a second SENTRi angle conversion', result.convert_sentri_elevation_to_grim)

    # Two half turns at -10 and +10 degrees, the second one seen from behind, make one full turn at -10.
    half, whole = np.arange(0., 181., 30.), np.arange(0., 361., 30.)
    halves = np.concatenate([point_targets(half, [-10.], F), point_targets(half + 180, [-10.], F)], 1)
    pair = dataset(half, [-10., 10.], F, field=halves)
    result = pair.combine_elevation_pair_to_azimuth_360(assumptions_attested=True)
    record('two half turns combined', result)
    agrees('two half turns combined', result, whole, [-10.], F, ['VV', 'HH'], point_targets(whole, [-10.], F))
    refused('half turns that were not confirmed', pair.combine_elevation_pair_to_azimuth_360)

    # A body on a turntable that is tilted, then turned. Radar, vertical and horizontal follow from two rotations.
    def wedge_frame(turn, tilt):
        turn, tilt = np.broadcast_arrays(np.radians(turn), np.radians(tilt))
        ct, st, cw, sw, zero, one = np.cos(turn), np.sin(turn), np.cos(tilt), np.sin(tilt), 0 * turn, 1 + 0 * turn
        spin = np.array([[ct, st, zero], [-st, ct, zero], [zero, zero, one]])
        lean = np.array([[cw, zero, -sw], [zero, one, zero], [sw, zero, cw]])
        look, across, up = np.moveaxis(np.einsum('ij...,jk...->ik...', lean, spin), 1, 0)
        return look, up, across

    def conic_frame(az, el):
        az, el = np.broadcast_arrays(np.radians(az), np.radians(el))
        ca, sa, ce, se = np.cos(az), np.sin(az), np.cos(el), np.sin(el)
        return np.array([ce * ca, ce * sa, se]), np.array([-se * ca, -se * sa, ce]), np.array([-sa, ca, 0 * sa])

    def body(frame, f):
        """Field of two small bodies with fixed polarizability, seen in a frame of look, vertical and horizontal."""
        look, up, across = frame
        shapes = np.array([[[1, .3, .1], [.3, .5, -.2], [.1, -.2, .8]], [[.2, 0, .4j], [0, -.6, .1], [.4j, .1, .3]]])
        path = np.einsum('i...,pi->...p', look, [[.012, -.006, .004], [-.01, .008, .002]])
        wave = np.exp(4j * np.pi * np.multiply.outer(path, f) * 1e9 / C)
        return np.stack([np.einsum('i...,pij,j...,...pf->...f', a, shapes, b, wave)
                         for a in (up, across) for b in (up, across)], -1)

    f, turn, tilt = np.array([2., 3.]), np.arange(0., 360., 2.), np.array([-4., -2., 0., 2., 4.])
    wedge = dataset(turn, tilt, f, ['VV', 'VH', 'HV', 'HH'], field=body(wedge_frame(turn[:, None], tilt), f),
                    units={'angular_coordinate_system': 'wedge_turntable'})
    result = ops.wedge_to_conic(wedge)
    p.value('tilted turntable to conic cuts: every 20th look', result.rcs[::10])
    p.text('tilted turntable to conic cuts: history', result.history)
    truth = body(conic_frame(result.azimuths[:, None], result.elevations), f)
    p.value('tilted turntable to conic cuts: covered share', np.isfinite(result.power).mean())
    agrees('tilted turntable to conic cuts', result, np.arange(-180., 180., 2.), tilt, f, ['VV', 'VH', 'HV', 'HH'],
           np.where(np.isfinite(result.rcs), truth, np.nan), 2e-3)
    short = ops.wedge_to_conic(dataset(turn, tilt, f, ['VV', 'VH', 'HV', 'HH'], field=wedge.rcs.astype('c8'),
                                       units={'angular_coordinate_system': 'wedge_turntable'}))
    near('tilted turntable in single precision', short.rcs, result.rcs, 1e-6)
    p.text('tilted turntable in single precision: result', f'{short.power.dtype} {short.rcs.dtype}')
    look = wedge_frame(50., 3.)[0]
    where = np.degrees([np.arctan2(look[1], look[0]), np.arcsin(look[2])])
    near('direction of one tilted look', np.ravel(wedge_to_conic_geometry_deg(50., 3.)), where)
    near('one scattering matrix turned to conic axes', rotate_wedge_jones_to_conic(
        body(wedge_frame(50., 3.), f).reshape(2, 2, 2), 50., 3.).reshape(2, 4), body(conic_frame(*where), f))
    level = dataset(turn, [0.], f, ['VV'], field=body(wedge_frame(turn[:, None], np.zeros(1)), f)[..., :1])
    agrees('level turntable relabeled', ops.wedge_to_conic(level), np.arange(-180., 180., 2.), [0.], f, ['VV'],
           body(conic_frame(np.arange(-180., 180., 2.)[:, None], np.zeros(1)), f)[..., :1])
    refused('one tilted turntable cut', lambda: ops.wedge_to_conic(ops.crop_dataset(wedge, elevations=[2.])))
    refused('a tilted turntable without cross channels', lambda: ops.wedge_to_conic(
        ops.crop_dataset(wedge, polarizations=['VV', 'HH'])))

with p.step('widths and cross sections'):
    # An extrusion of length L has sigma = 2 L^2 / wavelength times its width, so dBke = dBsm + 10 log10(pi / L^2).
    grid, length = dataset(), .6
    result = ops.convert_extrusion(grid, to='dbke', length_m=length)
    record('dBsm to dBke', result)
    near('dBsm to dBke: displayed levels', result.rcs_to_display_db(result.rcs, F[:, None]),
         db(grid.rcs) + 10 * np.log10(np.pi / length ** 2))
    near('dBsm to dBke keeps the phase', np.angle(result.rcs), np.angle(grid.rcs))
    back = ops.convert_extrusion(result, to='dbsm', length_m=length)
    agrees('dBke back to dBsm', back, AZ, EL, F, ['VV', 'HH'], grid.rcs)
    p.text('dBke back to dBsm: labels', json.dumps(back.units, sort_keys=True))
    refused('dBke to dBsm on data already in dBsm', lambda: ops.convert_extrusion(grid, to='dbsm', length_m=length))

with p.step('time gate'):
    f = np.linspace(8, 12, 81)                                          # 5 cm steps repeat every 3 m of range
    look, tone = np.arange(4.), np.exp(-4j * np.pi * f * 1e9 / C * np.array([[-.4], [.6]]))
    echoes = [np.multiply.outer(np.exp(1j * look) * size, line)[:, None, :, None] for size, line in zip((1, .5), tone)]
    both = dataset(look, [0.], f, ['VV'], field=sum(echoes))
    geometry = ops.gate_geometry(both)
    near('time gate: range cell and span', [geometry['resolution_m'], geometry['unambiguous_m']],
         [C / 2 / (81 * .05e9), C / 2 / .05e9])
    limits = ops.gate_preview_limits(both)
    p.text('time gate: preview window', limits['window'])
    p.value('time gate: point width in m', limits['point_width_m'])
    span = {'start_m': -.7, 'stop_m': -.1}
    kept = ops.time_gate(both, **span)
    record('time gate around the near echo', kept)
    inner = slice(10, -10)                                              # the band edges ripple
    near('time gate keeps the near echo', kept.rcs[:, :, inner], echoes[0][:, :, inner], .03)
    near('a lone echo at the gate centre is untouched', ops.time_gate(
        dataset(look, [0.], f, ['VV'], field=echoes[0]), **span).rcs, echoes[0], 1e-9)
    removed = ops.time_gate(both, mode='remove', **span)
    plain = ops.time_gate(both, compensate=False, taper=.5, **span)
    p.check('time gate removes the near echo', np.abs(removed.rcs - echoes[1])[:, :, inner].max() < .05)
    rest = ops.time_gate(both, mode='remove', taper=.5, **span)
    near('kept and removed parts add up', plain.rcs + rest.rcs, both.rcs)
    minus = dataset(look, [0.], f, ['VV'], field=both.rcs.conj(), extra={'time_convention': 'exp(-jwt)'})
    near('time gate of exp(-jwt) data', ops.time_gate(minus, **span).rcs, kept.rcs.conj())
    for name, gate in (('before', None), ('after', {**span, 'taper': .2, 'mode': 'keep', 'compensate': True})):
        ranges, profile = ops.down_range_profile(both, elevation_index=0, polarization_index=0, gate=gate)
        p.value(f'down range profile {name} the gate: range in m', ranges)
        p.value(f'down range profile {name} the gate: power', profile)
        p.check(f'down range profile {name} the gate peaks at the near echo', abs(ranges[profile.argmax()] + .4) < .01)
    gap = both.rcs.copy()
    gap[1, 0, 40, 0] = np.nan
    p.value('looks left by a time gate with a missing tone', np.isfinite(ops.time_gate(
        dataset(look, [0.], f, ['VV'], field=gap), **span).power[:, 0, 0, 0]))
    refused('a gate narrower than a range cell', lambda: ops.time_gate(both, start_m=0., stop_m=.03))
    refused('a gate beyond the unambiguous range', lambda: ops.time_gate(both, start_m=0., stop_m=1.6))
    refused('a time gate on uneven tones', lambda: ops.time_gate(dataset(f=f ** 1.1), **span))

with p.step('phase center'):
    # Moving the reference to t multiplies the field by exp(-j 2k u.t), u pointing to the radar.
    offset = np.array([.4, -.25, .15])
    grid = dataset()
    shift = np.exp(-4j * np.pi * np.multiply.outer(np.einsum('i...,i->...', conic_frame(AZ[:, None], EL)[0], offset),
                                                   F * 1e9 / C))[..., None]
    x, y, z = offset
    result = ops.translate_phase_center(grid, x_m=x, y_m=y, z_m=z)
    record('phase center moved', result)
    agrees('phase center moved', result, AZ, EL, F, ['VV', 'HH'], grid.rcs * shift)
    again = ops.translate_phase_center(result, x_m=-x, y_m=-y, z_m=-z)
    agrees('phase center moved and back', again, AZ, EL, F, ['VV', 'HH'], grid.rcs)
    p.value('phase center moved and back: total offset in m', json.loads(
        str(again.extra['phase_center_translation_json']))['total_offset_m'])
    same = {'in radians and hertz': grid.convert_axis_units(azimuth='rad', elevation='rad', frequency='Hz'),
            'with polar angles': dataset(el=90 - EL, field=grid.rcs, extra={
                'sentri_elevation_convention': 'sentri_theta_top_zero'})}
    for name, other in same.items():
        near(f'phase center moved, {name}', ops.translate_phase_center(other, x_m=x, y_m=y, z_m=z).rcs,
             grid.rcs * shift)
    minus = dataset(field=grid.rcs.conj(), extra={'time_convention': 'exp(-jwt)'})
    near('phase center moved, exp(-jwt) data', ops.translate_phase_center(minus, x_m=x, y_m=y, z_m=z).rcs,
         (grid.rcs * shift).conj())
    refused('a phase center move of nothing', lambda: ops.translate_phase_center(grid, x_m=0., y_m=0., z_m=0.))
    refused('a phase center move without phase', lambda: ops.translate_phase_center(
        grid.incoherent_add(grid), x_m=x, y_m=y, z_m=z))

with p.step('other ways of storing samples'):
    # Kept as power and phase, as a raw solver field, in single precision or on disk, the same field must give the
    # results that were compared with closed forms above.
    az, f = np.arange(-180., 180., 30.), np.linspace(8, 10, 9)
    field, raw = point_targets(az, EL, f), {'rcs_linear_quantity': 'sigma_3d', 'rcs_log_unit': 'dBsm'}
    plain, second = dataset(az, EL, f), dataset(az, EL, f, field=.5j * point_targets(az + 4, EL, f))
    kinds = {
        'power and phase': (RcsGrid(az, EL, f, ['VV', 'HH'], rcs_power=np.abs(field) ** 2, rcs_phase=np.angle(field),
                                    units=UNITS), 1e-12),
        'raw solver field': (dataset(az, EL, f, field=field / np.sqrt(4 * np.pi), units=raw,
                                     rcs_storage_domain='raw_field'), 1e-12),
        'single precision': (dataset(az, EL, f, field=field.astype('c8')), 1e-6),
        'samples on disk': (load_dataset(plain.save(at('plain.grim')), storage='disk'), 1e-12),
        'results on disk': (plain, 1e-12)}
    actions = {
        'coherent sum': lambda g, s: g.coherent_add(s), 'coherent difference': lambda g, s: g.coherent_subtract(s),
        'power sum': lambda g, s: g.incoherent_add(s), 'ratio': lambda g, s: ops.coherent_divide(g, s),
        'level difference': lambda g, s: g.arithmetic_db_subtract(s), 'offset': lambda g, s: ops.offset_db(g, -7.),
        'phase flip': lambda g, s: ops.flip_phase(g), 'copy': lambda g, s: ops.duplicate_dataset(g),
        'mirror': lambda g, s: g.mirror_about_azimuth(5.),
        'shift': lambda g, s: ops.shift_dataset(g, azimuth_degrees=1., phase_degrees=40.),
        'wrap': lambda g, s: g.wrap_azimuth('0_360'), 'swap': lambda g, s: g.swap_elevation_azimuth(),
        'crop': lambda g, s: ops.crop_dataset(g, azimuth_stride=2, frequency_range=(8.5, 9.5)),
        'regrid': lambda g, s: ops.regrid_axis(g, 'frequency', values=f[:-1] + .1),
        'alignment': lambda g, s: g.align_to(dataset(az[:-1] + 10, EL, f), mode='interp'),
        'decimation': lambda g, s: ops.decimate_axis(g, axis='frequency', factor=3, mode='coherent'),
        'sliding median': lambda g, s: ops.medianize_azimuth(g, window_degrees=60., slide_degrees=30.),
        'mean power': lambda g, s: g.statistics_dataset('mean', 'azimuth'),
        'mean field': lambda g, s: g.statistics_dataset('mean', 'azimuth', domain='complex'),
        'join': lambda g, s: RcsGrid.join_many(ops.crop_dataset(g, azimuth_range=(-180, 0)),
                                            ops.crop_dataset(g, azimuth_range=(0, 180))),
        'merge': lambda g, s: ops.stitch_datasets(g, s, policy='coherent-mean'),
        'common part': lambda g, s: RcsGrid.overlap_many(g, s)[0],
        'calibration': lambda g, s: g.range_calibrate(s, plain, .1),
        'dBke conversion': lambda g, s: ops.convert_extrusion(g, to='dbke', length_m=.5),
        'time gate': lambda g, s: ops.time_gate(g, start_m=-.2, stop_m=.1),
        'phase center': lambda g, s: ops.translate_phase_center(g, x_m=.1, y_m=.2, z_m=-.3)}
    expected = {action: run(plain, second) for action, run in actions.items()}
    for kind, (grid, tol) in kinds.items():
        wrong, precision = [], []
        for action, run in actions.items():
            with operation_result_storage('disk' if kind == 'results on disk' else 'memory'):
                got = run(grid, dataset(az, EL, f, field=second.rcs.astype(grid.rcs.dtype)))
            want = expected[action]
            error = max(misfit(got.power, want.power), misfit(got.rcs, want.rcs))
            if not error <= tol or got.units.get('rcs_log_unit', 'dBsm') != want.units.get('rcs_log_unit', 'dBsm'):
                wrong.append(f'{action} is off by {error:.0e}')
            precision.append(f'{action}: {got.power.dtype} {got.rcs.dtype}')
        p.check(f'operations do not depend on storage: {kind}', not wrong, '; '.join(wrong))
        if kind == 'single precision':
            p.text('precision of results from single precision samples', '\n'.join(precision))
    # One sample with a level but no phase. Results that need that phase are refused, lose theirs or leave it out.
    angle = np.angle(field)
    angle[2, 1, 3, 0] = np.nan
    patchy = RcsGrid(az, EL, f, ['VV', 'HH'], rcs_power=np.abs(field) ** 2, rcs_phase=angle, units=UNITS)
    effects = []
    for action, run in actions.items():
        want = expected[action]
        try:
            got = run(patchy, second)
        except ValueError as error:
            effects.append(f'{action}: refused, {error}')
            continue
        same = np.isclose(got.rcs, want.rcs, rtol=0, atol=1e-9) | ~np.isfinite(got.rcs)
        effects.append(f'{action}: {np.isnan(got.power).sum()} samples without level, '
                       f'{np.isnan(got.phase).sum()} without phase, {(~same).sum()} with another field')
    message('one unknown phase', '\n'.join(effects))

with p.step('large datasets'):
    # Readers and operations work through their samples in blocks of up to 262144; here every one needs several.
    az, el, f = np.arange(-180., 180., .5), np.array([-5., 5.]), np.linspace(8, 10, 97)
    field = point_targets(az, el, f)
    one = field.copy()
    one[160:180, 0, 40:60] = one[670:680, 1, 90:, 0] = np.nan          # gaps across the borders of the blocks
    two = (.4 - .3j) * field[::-1, :, ::-1]
    a, b = dataset(az, el, f, field=one), dataset(az, el, f, field=two)
    power, k = np.abs(one) ** 2, 2 * np.pi * f[:, None] * 1e9 / C
    toward = np.exp(-2j * np.multiply.outer(np.einsum('i...,i->...', conic_frame(az[:, None], el)[0], [.1, .2, -.3]),
                                            k[:, 0]))[..., None]
    results = {
        'coherent sum': (a.coherent_add(b), one + two), 'coherent difference': (a.coherent_subtract(b), one - two),
        'power sum': (a.incoherent_add(b), power + np.abs(two) ** 2), 'ratio': (ops.coherent_divide(a, b), one / two),
        'level difference': (a.arithmetic_db_subtract(b), power / np.abs(two) ** 2),
        'offset': (ops.offset_db(a, 6.), one * 10 ** .3), 'phase flip': (ops.flip_phase(a), one.conj()),
        'phase shift': (ops.shift_dataset(a, phase_degrees=90.), 1j * one),
        'mirror': (a.mirror_about_azimuth(0.), one[::-1]), 'wrap': (a.wrap_azimuth('0_360'), np.roll(one, -360, 0)),
        'swap': (a.swap_elevation_azimuth(), one.transpose(1, 0, 2, 3)),
        'crop': (ops.crop_dataset(a, azimuth_stride=3, frequency_range=(8.5, 9.5)), one[::3, :, 24:73]),
        'regrid': (ops.regrid_axis(a, 'frequency', values=(f[1:] + f[:-1]) / 2), (one[:, :, 1:] + one[:, :, :-1]) / 2),
        'power regrid': (ops.regrid_axis(a.incoherent_add(a), 'azimuth', values=az[:-1] + .25), power[1:] + power[:-1]),
        'decimation': (ops.decimate_axis(a, axis='azimuth', factor=5, mode='power'),
                       np.nanmean(power.reshape(144, 5, 2, 97, 2), 1)),
        'join': (RcsGrid.join_many(ops.crop_dataset(a, azimuth_range=(0, 180)),
                                   ops.crop_dataset(a, azimuth_range=(-180, 9))), one),
        'merge': (ops.stitch_datasets(a, b, policy='coherent-mean'), np.where(np.isfinite(one), (one + two) / 2, two)),
        'calibration': (a.range_calibrate(b, a, 0.), np.where(np.isfinite(one), one * one / two, np.nan)),
        'dBke conversion': (ops.convert_extrusion(a, to='dbke', length_m=.5), one * np.sqrt(np.pi / k / .25)),
        'phase center': (ops.translate_phase_center(a, x_m=.1, y_m=.2, z_m=-.3), one * toward)}
    for name, (grid, truth) in results.items():
        near(f'large dataset: {name}', grid.rcs if np.iscomplexobj(truth) else grid.power, truth)
    # A population above 65536 samples is reduced from a stream of blocks.
    pool = power.transpose(0, 2, 1, 3).reshape(-1, 2, 2)
    both_axes = 'azimuth', 'frequency'
    for name, args, options, truth in (
            ('mean', ('mean', both_axes), {}, np.nanmean(pool, 0)),
            ('median', ('median', both_axes), {}, np.nanmedian(pool, 0)),
            ('maximum', ('max', both_axes), {}, np.nanmax(pool, 0)),
            ('spread', ('std', both_axes), {}, np.nanstd(pool, 0)),
            ('95th percentile', ('p95', both_axes), {}, rank(pool, 95)[0]),
            ('interpolated percentile', ('percentile', both_axes), {'percentile': 30., 'interpolate': True},
             np.nanpercentile(pool, 30, axis=0)),
            ('mean field', ('mean', both_axes), {'domain': 'complex'}, np.nanmean(one, (0, 2)))):
        result = a.statistics_dataset(*args, **options)
        near(f'large dataset: {name}', (result.rcs if np.iscomplexobj(truth) else result.power)[0, :, 0], truth)
        p.value(f'large dataset: {name}', result.power[0, :, 0])
    few = ops.crop_dataset(b, azimuths=az[::90])
    gated, alone = (ops.time_gate(grid, start_m=-.3, stop_m=.2).rcs for grid in (b, few))
    near('a cut is gated the same way in a large dataset and alone', gated[::90], alone)
    a.save(at('large'), compressed=False), a.save(at('packed'), compressed=True)
    b.save_pio(at('large.pio'), el_idx=1, pol_idx=0, precision='double')
    b.save_ptm(at('large.ptm'), el_idx=1, pol_idx=0)
    write_flat_csv(ops.crop_dataset(a, elevations=[-5.], polarizations=['VV']), at('large.csv'), include_phase=True)
    cut = two[:, 1:, :, :1]
    for name, truth, tol in (('large.grim', one, 0), ('packed.grim', one, 0), ('large.pio', cut, 0),
                             ('large.ptm', cut, 1e-7)):
        for storage in ('memory', 'disk'):
            near(f'{name} read to {storage}', load_dataset(at(name), storage=storage).rcs, truth, tol)
    near('large.csv', load_dataset(at('large.csv')).rcs, one[:, :1, :, :1])


# --- the Datasets sidebar ----------------------------------------------------
BUTTONS = """coherent_add coherent_sub coherent_div incoherent_add incoherent_sub dbdiff join overlap slice stats
    percentile align interpolate mirror wrap shift round offset extrusion flip_phase medianize duplicate
    provenance axis_units swap_el_az wedge_to_conic phase_center time_gate el_to_az360 range_cal decimate
    sentri_elevation dataset_load dataset_save dataset_save_all dataset_export dataset_delete""".split()


def settle(what):
    """Wait until no dataset job is running."""
    p.pump(lambda: not window._background_job_active() and window._background_worker is None, what=what)


def select(*rows):
    """Ctrl-click rows in operand order; the last one is the active dataset."""
    table.clearSelection()
    for row in rows:
        table.setCurrentCell(row, 0, QItemSelectionModel.Select | QItemSelectionModel.Rows)


def answer(kind, fill=lambda dialog: None):
    """Fill in the next dialogs of this class and press the button that accepts them."""
    def handle(dialog):
        fill(dialog)
        box = dialog.findChild(QDialogButtonBox)
        next(b for b in box.buttons() if box.buttonRole(b) == QDialogButtonBox.AcceptRole).click()
        return dialog.result()
    p.on_dialog[kind] = handle


def key(name):
    """Press a keyboard shortcut of the main window and return how many rows it adds."""
    before = table.rowCount()
    QTest.keySequence(window, QKeySequence(name))
    settle(name)
    return table.rowCount() - before


def grid_of(name):
    return table.item(row_of[name], 0).data(Qt.UserRole)


def row_text(row):
    return ' | '.join(table.item(row, column).text() for column in range(2))


def load(name, start):
    """Start loading files and return the datasets that were added to the table."""
    before = table.rowCount()
    start()
    settle(f'loading {name}')
    message(f'{name}: status', window.status.currentMessage().replace(' Loaded in parallel.', ''))
    p.text(f'{name}: rows', '\n'.join(row_text(row) for row in range(before, table.rowCount())))
    return [table.item(row, 0).data(Qt.UserRole) for row in range(before, table.rowCount())]


with p.step('open the main window'):
    from PySide6.QtCore import QItemSelectionModel, Qt
    from PySide6.QtGui import QKeySequence
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPlainTextEdit
    window = p.window()
    table = window.table
    p.text('operation buttons', '\n'.join(
        f"{getattr(window, 'btn_' + name).text()}: {getattr(window, 'btn_' + name).toolTip()}" for name in BUTTONS))

with p.step('load files into the window'):
    # Everything measured on the same angles and tones, then the special cuts some operations need.
    looks, tilts, tones = np.arange(-180., 180., 30.), np.array([-10., 10.]), np.linspace(8, 10, 9)
    model = point_targets(looks, tilts, tones)
    support = .5j * point_targets(looks + 4, tilts, tones)
    sphere = 1.5 + .2 * point_targets(looks + 9, tilts, tones)
    sources = {
        'model': dataset(looks, tilts, tones, field=model), 'support': dataset(looks, tilts, tones, field=support),
        'sphere': dataset(looks, tilts, tones, field=sphere), 'left': dataset(looks[:8], tilts, tones, field=model[:8]),
        'right': dataset(looks[5:], tilts, tones, field=model[5:]), 'halves': pair, 'polar': polar, 'turntable': level,
        'echoes': both}
    row_of = {name: row for row, name in enumerate(sources)}
    paths = [grid.save(at(f'{name}.grim')) for name, grid in sources.items()]
    p.files.append(paths[:5])
    first = load('Load button', window.btn_dataset_load.click)
    rest = load('dropped files', lambda: table.files_dropped.emit(paths[5:] + ['notes.docx']))
    p.check('the window loads every bit', all(np.array_equal(grid.power, sources[name].power, equal_nan=True)
                                              for name, grid in zip(sources, first + rest)))
    for rows in ((), (0,), (0, 1), (0, 1, 2)):
        select(*rows)
        p.text(f'buttons enabled with {len(rows)} rows selected', ' '.join(
            name for name in BUTTONS if getattr(window, 'btn_' + name).isEnabled()))
    select(0)
    for axis in ('pol', 'freq', 'elev', 'az'):
        entries = getattr(window, 'list_' + axis)
        p.text(f'parameter list {axis}', f"{getattr(window, 'lbl_' + axis).text()}: "
                                         f"{' '.join(entries.item(n).text() for n in range(entries.count()))}")

def press(name, button, *sources, then=lambda: None):
    """Select datasets in operand order, click an operation and return the datasets it adds."""
    select(*(row_of[source] for source in sources))
    then()
    before = row_of[name] = table.rowCount()
    getattr(window, 'btn_' + button).click()
    settle(name)
    message(f'{name} button: status', window.status.currentMessage())
    p.text(f'{name} button: rows', '\n'.join(row_text(row) for row in range(before, table.rowCount())))
    return [table.item(row, 0).data(Qt.UserRole) for row in range(before, table.rowCount())]


def crop(dialog):
    dialog._rb_ranges.setChecked(True)
    for axis, low, high, stride in (('azimuth', -120, 95, 3), ('frequency', 8.4, 9.6, 2)):
        _, minimum, maximum, every = dialog._range_controls[axis]
        minimum.setValue(low), maximum.setValue(high), every.setValue(stride)


def regrid(dialog):
    dialog._axis.setCurrentIndex(dialog._axis.findData('frequency'))
    dialog._spin_start.setValue(8.125), dialog._spin_stop.setValue(9.9), dialog._spin_step.setValue(.25)


def shift(dialog):
    dialog._chk_el.setChecked(True), dialog._chk_phase.setChecked(True)
    dialog._spin_az.setValue(7.4), dialog._spin_el.setValue(-2), dialog._spin_phase.setValue(90)


def round_off(dialog):
    dialog._spin.setValue(0), dialog._chk_fr.setChecked(False)


def statistics(dialog):
    dialog.combo_stat.setCurrentText('max')
    dialog.chk_el.setChecked(False), dialog.chk_freq.setChecked(False), dialog.chk_broadcast.setChecked(False)


def percentile(dialog):
    dialog.spin_pct.setValue(75), dialog.chk_interpolate.setChecked(False)
    dialog.azimuth_bands.add_band('150', '-150')                    # through the +-180 seam
    dialog.frequency_bands.setChecked(True), dialog.frequency_bands.add_band('8.5', '9')


def decimate(dialog):
    dialog._axis.setCurrentIndex(dialog._axis.findData('frequency')), dialog._factor.setValue(3)
    dialog._mode.setCurrentIndex(dialog._mode.findData('coherent'))


def medianize(dialog):
    dialog._spin_window.setValue(60), dialog._spin_slide.setValue(30)


def extrusion(dialog):
    dialog._direction.setCurrentIndex(dialog._direction.findData('dbke'))
    dialog._spin.setValue(24), dialog._combo.setCurrentText('in')
    p.text('extrusion formula shown', dialog._formula.text())


def axis_units(dialog):
    for box, unit in ((dialog._azimuth, 'rad'), (dialog._elevation, 'rad'), (dialog._frequency, 'Hz')):
        box.setCurrentText(unit)


def phase_center(dialog):
    dialog.combo_unit.setCurrentText('in')
    for spin, inches in zip(dialog.spins, (12, -6, 3)):
        spin.setValue(inches)


def range_cal(dialog):
    dialog.combo_measured.setCurrentIndex(0), dialog.combo_exact.setCurrentIndex(1)     # support, then sphere
    dialog.spin_offset_in.setValue(10)


CASES = {}
with p.step('expected results of the buttons'):
    M, S, B = model, support, sphere
    PM, PS = np.abs(M) ** 2, np.abs(S) ** 2
    around = np.stack([np.nanmedian(np.take(PM, [n - 1, n, n + 1], 0, mode='wrap'), 0) for n in range(12)])
    tail = rank(np.concatenate([PM[[0, 1, 11]][:, :, k] for k in (2, 3, 4)]), 75)[0]
    move = np.einsum('i...,i->...', conic_frame(looks[:, None], tilts)[0], np.array([12, -6, 3]) * .0254)
    toward = np.exp(-4j * np.pi * np.multiply.outer(move, tones * 1e9 / C))[..., None]
    behind = np.exp(-4j * np.pi * tones * 1e9 * .254 / C)[:, None]
    turned = np.arange(0., 360., 30.)
    axes = looks, tilts, tones
    polar_axes = np.array([0., 45., 190., 200.]), EL, F
    level_axes = np.arange(-180., 180., 2.), np.zeros(1), np.array([2., 3.])
    # caption: button, datasets, dialog, how it is filled in, expected axes, expected field or power
    CASES = {
        'Coherent +': ('coherent_add', 'model support', '', None, axes, M + S),
        'Coherent -': ('coherent_sub', 'model support', '', None, axes, M - S),
        'Coherent - in the other order': ('coherent_sub', 'support model', '', None, axes, S - M),
        'Coherent divide': ('coherent_div', 'model support', '', None, axes, M / S),
        'Incoherent +': ('incoherent_add', 'model support', '', None, axes, PM + PS),
        'Level difference': ('dbdiff', 'support model', '', None, axes, PS / PM),
        'Join': ('join', 'left right', 'JoinDialog', None, axes, M),
        'Crop': ('slice', 'model', 'CropDialog', crop, (looks[[2, 5, 8]], tilts, tones[[2, 4, 6]]),
                 M[2:9:3, :, 2:7:2]),
        'Align': ('align', 'left model', 'AlignDialog', None, (looks[:8], tilts, tones), M[:8]),
        'Regrid': ('interpolate', 'model', 'RegridDialog', regrid, (looks, tilts, np.arange(8.125, 9.9, .25)),
                   (M[:, :, 1:] + M[:, :, :-1])[:, :, :8] / 2),
        'Mirror': ('mirror', 'model', 15., None, (30 - looks[::-1], tilts, tones), M[::-1]),
        'Wrap': ('wrap', 'model', 'WrapDialog', None, (turned, tilts, tones), np.roll(M, -6, 0)),
        'Shift': ('shift', 'model', 'ShiftDialog', shift, (looks + 7.4, tilts - 2, tones), 1j * M),
        'Round': ('round', 'Shift', 'RoundDialog', round_off, (looks + 7, tilts - 2, tones), 1j * M),
        'Offset': ('offset', 'model', 3., None, axes, M * 10 ** .15),
        'Flip Phase': ('flip_phase', 'model', '', None, axes, M.conj()),
        'Duplicate': ('duplicate', 'model', '', None, axes, M),
        'Swap El/Az': ('swap_el_az', 'model', '', None, (tilts, looks, tones), M.transpose(1, 0, 2, 3)),
        'Statistics': ('stats', 'model', 'StatisticsDialog', statistics, ([looks.mean()], tilts, tones),
                       PM.max(0, keepdims=True)),
        'Percentile': ('percentile', 'model', 'PercentileDialog', percentile, (looks[[0, 1, 11]], tilts, tones[2:5]),
                       np.broadcast_to(tail[:, None], (3, 2, 3, 2))),
        'Decimate': ('decimate', 'model', 'DecimateDialog', decimate, (looks, tilts, tones[1::3]),
                     M.reshape(12, 2, 3, 3, 2).mean(3)),
        'Medianize': ('medianize', 'model', 'MedianizeDialog', medianize, axes, around),
        'Axis Units': ('axis_units', 'model', 'AxisUnitsDialog', axis_units,
                       (np.radians(looks), np.radians(tilts), tones * 1e9), M),
        'dBsm to dBke': ('extrusion', 'model', 'ExtrusionConversionDialog', extrusion, axes,
                         M * np.sqrt(C / (2 * .6096 ** 2 * tones * 1e9))[:, None]),
        'Phase Center': ('phase_center', 'model', 'PhaseCenterDialog', phase_center, axes, M * toward),
        'Range Cal': ('range_cal', 'model', 'RangeCalibrationDialog', range_cal, axes, M * B * behind / S),
        'El to Az360': ('el_to_az360', 'halves', '', None, (whole, [-10.], F), point_targets(whole, [-10.], F)),
        'SENTRi El to GRIM': ('sentri_elevation', 'polar', '', None, polar_axes, point_targets(*polar_axes)),
        'Wedge to Conic': ('wedge_to_conic', 'turntable', 'WedgeConicDialog', None, level_axes,
                           body(conic_frame(level_axes[0][:, None], level_axes[1]), level_axes[2])[..., :1])}

for name, (button, used, dialog, fill, expected, truth) in CASES.items():
    with p.step(f'{name} button'):
        if isinstance(dialog, float):
            p.inputs.append(dialog)
        elif dialog:
            answer(dialog, *[fill] * bool(fill))
        grid, = press(name, button, *used.split())
        p.value(f'{name} button: power', grid.power)
        channels = [str(channel) for channel in (grid.polarizations if truth.shape[3] == 1 else ['VV', 'HH'])]
        agrees(f'{name} button gives the expected dataset', grid, *expected, channels, truth)

with p.step('buttons with more than one outcome'):
    for part, grid in zip(('first', 'second'), press('Overlap', 'overlap', 'left', 'right')):
        agrees(f'Overlap button gives the common part of the {part}', grid, looks[5:8], tilts, tones, ['VV', 'HH'],
               M[5:8])
    window.activateWindow()
    select(row_of['left'], row_of['right'])
    answer('JoinDialog')
    p.text('rows added by keyboard shortcuts', ' '.join(
        f'{keys}:{key(keys)}' for keys in ('Ctrl+J', 'Ctrl+Shift+O')))
    select(row_of['model'], row_of['support'])
    p.text('rows added by arithmetic shortcuts', ' '.join(
        f'{keys}:{key(keys)}' for keys in ('Ctrl++', 'Ctrl+=', 'Ctrl+-')))
    p.check('Join button stops at contradicting samples',
            not press('Join of different data', 'join', 'model', 'support'))
    answer('JoinDialog', lambda dialog: dialog._policy.setCurrentIndex(dialog._policy.findData('power-mean')))
    grid, = press('Merge by power', 'join', 'model', 'support')
    agrees('Join button averages power on request', grid, *axes, ['VV', 'HH'], (PM + PS) / 2)
    p.check('Incoherent - button refuses negative power',
            not press('Incoherent -', 'incoherent_sub', 'support', 'model'))

    def pick():
        for entries, rows in ((window.list_az, [1, 4]), (window.list_elev, [1]), (window.list_freq, [0, 8])):
            entries.select_rows(rows, clear=True)
        window.list_pol.select_rows([n for n in range(2) if window.list_pol.item(n).text() == 'HH'], clear=True)

    answer('CropDialog')
    grid, = press('Slice', 'slice', 'model', then=pick)
    agrees('Crop button keeps the values picked in the lists', grid, looks[[1, 4]], tilts[1:], tones[[0, 8]], ['HH'],
           M[[1, 4]][:, 1:][:, :, [0, 8]][..., 1:])

    def seam(dialog):
        p.text('crop dialog', '\n'.join(label.text() for label in dialog.findChildren(QLabel)))
        dialog._rb_ranges.setChecked(True)
        _, minimum, maximum, _ = dialog._range_controls['azimuth']
        minimum.setValue(150), maximum.setValue(-120)

    # Whether such a crop runs through 180 degrees or keeps the rest of the turn is GRIM's choice: recorded only.
    answer('CropDialog', seam)
    grid, = press('Crop from 150 to -120', 'slice', 'model')
    p.value('Crop from 150 to -120 button: looks', grid.azimuths)
    p.value('Crop from 150 to -120 button: power', grid.power)
    answer('AlignDialog', lambda dialog: dialog._radio_interp.setChecked(True))
    grid, = press('Align by interpolation', 'align', 'Regrid', 'model')
    agrees('Align button interpolates on request', grid, *CASES['Regrid'][4], ['VV', 'HH'], CASES['Regrid'][5])

    def wrap(dialog):
        dialog._wrap_phase.setChecked(True), dialog._rb_pm180.setChecked(True)

    answer('WrapDialog', wrap)
    grid, = press('Wrap back', 'wrap', 'Wrap')
    agrees('Wrap button returns to -180...180', grid, *axes, ['VV', 'HH'], M)
    p.inputs.append(-3.)
    pair_of = press('Offset of two', 'offset', 'support', 'right')
    for grid, (first_look, truth) in zip(pair_of, ((0, S), (5, M[5:]))):
        agrees(f'Offset button on two datasets, {len(truth)} looks', grid, looks[first_look:], tilts, tones,
               ['VV', 'HH'], truth * 10 ** -.15)

    def gate(dialog):
        dialog.spin_start.setValue(-.7 / .0254), dialog.spin_stop.setValue(-.1 / .0254)
        dialog.update_preview()
        p.text('time gate dialog', '\n'.join([dialog.range_limits.text(), dialog.preview_status.text(),
                                              dialog._axes.get_xlabel(), dialog._axes.get_ylabel()]))
        for line in dialog._axes.lines[:2]:
            p.value(f'time gate dialog: range of {line.get_label()}', line.get_xdata())
            p.value(f'time gate dialog: level of {line.get_label()}', line.get_ydata())

    answer('TimeGateDialog', gate)
    grid, = press('Time Gate', 'time_gate', 'echoes')
    p.value('Time Gate button: field', grid.rcs)
    near('Time Gate button keeps the near echo', grid.rcs[:, :, 10:-10], echoes[0][:, :, 10:-10], .03)

with p.step('Provenance, audit and support reference'):
    def read(name):
        def handle(dialog):
            message(name, dialog.findChild(QPlainTextEdit).toPlainText())
            return QDialog.Rejected                                 # these dialogs only have a Close button
        return handle

    p.on_dialog['DatasetProvenanceDialog'] = read('provenance shown')
    press('Provenance', 'provenance', 'polar')
    p.on_dialog['DatasetAuditDialog'] = read('audit shown')
    select(row_of['turntable'])
    window._audit_selected_datasets()
    settle('the audit')
    answer('SupportReferenceDifferenceDialog', lambda dialog: p.text('support reference roles', ' - '.join(
        [dialog.combo_target.currentText(), dialog.combo_support.currentText()])))
    select(row_of['model'], row_of['support'])
    before = table.rowCount()
    window._support_reference_difference_selected()
    settle('the support reference difference')
    message('support reference: status', window.status.currentMessage())
    agrees('support reference difference', table.item(before, 0).data(Qt.UserRole), *axes, ['VV', 'HH'], M - S)

def menu(button, caption):
    """Click an entry of a button's menu."""
    next(action for action in getattr(window, 'btn_' + button).menu().actions() if caption in action.text()).trigger()


with p.step('saving and exporting from the window'):
    folder = p.work / 'exports'
    folder.mkdir()
    # Save: the row changes from unsaved to its file, and the file holds the result.
    p.files.append(folder / 'sum')
    select(row_of['Coherent +'])
    window.btn_dataset_save.click()
    settle('saving one dataset')
    message('Save button: status', window.status.currentMessage())
    p.text('Save button: row', row_text(row_of['Coherent +']))
    agrees('Save button writes the result', load_dataset(str(folder / 'sum.grim')), *axes, ['VV', 'HH'], M + S)
    p.files.append(folder)
    select(row_of['Coherent -'], row_of['Mirror'])
    window.btn_dataset_save.click()
    settle('saving two datasets')
    p.answer_yes = False
    p.files.append(folder / 'sum.grim')
    select(row_of['Coherent +'])
    window.btn_dataset_save.click()
    message('Save button over an existing file, answered No: status', window.status.currentMessage())
    p.answer_yes = True
    p.files.append(folder)
    window.btn_dataset_save_all.click()                              # two results are both called "model + support"
    message('Save All button: status', window.status.currentMessage())
    # Several cuts give one file per channel and elevation.
    p.inputs.append('Double precision (64-bit real/imag)')
    p.files.append(folder)
    select(row_of['model'])
    menu('dataset_export', 'Pioneer')
    settle('the Pioneer export')
    message('Pioneer export: status', window.status.currentMessage())
    p.files.append(folder / 'one cut.ptm')
    select(row_of['Time Gate'])
    menu('dataset_export', 'PTM')
    settle('the PTM export')
    message('PTM export: status', window.status.currentMessage())

    batch = p.work / 'batch'
    batch.mkdir()
    p.inputs.append('Single precision (32-bit real/imag)')
    for kind in ('Pioneer', 'PTM'):
        p.files.append(batch)
        select(row_of['Time Gate'], row_of['echoes'])
        menu('dataset_export', kind)
        settle(f'the {kind} export of two datasets')
        message(f'{kind} export of two datasets: status', window.status.currentMessage())
    p.text('files exported from two datasets', '\n'.join(sorted(path.name for path in batch.iterdir())))
    for path in sorted(batch.iterdir()):
        source = grid_of('Time Gate') if path.name.startswith('d001') else both
        near(f'export of two datasets: {path.name}', load_dataset(str(path)).rcs, source.rcs, 1e-6)

    def level_only(dialog):
        box = dialog._combo_scale
        p.text('CSV export scales', ' | '.join(box.itemText(n) for n in range(box.count())))
        dialog._chk_simple.setChecked(False), dialog._chk_phase.setChecked(True)

    answer('ExportCsvDialog', level_only)
    p.files.append(folder / 'table')
    select(row_of['Regrid'])
    menu('dataset_export', 'CSV')
    settle('the CSV export')
    message('CSV export: status', window.status.currentMessage())
    p.text('exported files', '\n'.join(sorted(path.name for path in folder.iterdir())))
    agrees('Pioneer export of one cut', load_dataset(str(folder / 'model_p001_HH_el0001_10.pio')), looks, [10.], tones,
           ['HH'], M[:, 1:, :, 1:])
    near('PTM export of the gated cut', load_dataset(str(folder / 'one cut.ptm')).rcs, grid_of('Time Gate').rcs, 1e-6)
    agrees('CSV export of the regridded dataset', load_dataset(str(folder / 'table.csv')), *CASES['Regrid'][4],
           ['VV', 'HH'], CASES['Regrid'][5])

with p.step('editing, deleting and restoring rows'):
    select(row_of['Duplicate'])
    entries = window.list_az
    entries.model().setData(entries.model().index(2, 0), '200')     # -120 becomes 200 and moves to the end
    message('azimuth edited in the list: status', window.status.currentMessage())
    order = [0, 1, *range(3, 12), 2]
    agrees('azimuth edited in the list', grid_of('Duplicate'), np.append(looks[order[:-1]], 200), tilts, tones,
           ['VV', 'HH'], M[order])
    entries.model().setData(entries.model().index(2, 0), 'north')
    message('a word typed as an azimuth: status', window.status.currentMessage())
    p.text('a word typed as an azimuth: list', entries.item(2).text())
    table.item(row_of['Duplicate'], 0).setText('model, one look moved')
    names = [row_text(row) for row in range(table.rowCount())]
    p.text('renamed row', names[row_of['Duplicate']])
    p.answer_yes = False
    select(row_of['Wrap'], row_of['Shift'])
    QTest.keyClick(table, Qt.Key_Delete)
    p.check('answering No keeps unsaved datasets', table.rowCount() == len(names))
    p.answer_yes = True
    window.btn_dataset_delete.click()
    p.text('deleted rows: status', window.status.currentMessage())
    p.value('rows after deleting two', table.rowCount())
    window.action_dataset_undo_delete.trigger()
    p.text('restored rows: status', window.status.currentMessage())
    p.check('Undo Delete restores the same rows', [row_text(row) for row in range(table.rowCount())] == names)
    agrees('a restored dataset is unharmed', grid_of('Wrap'), turned, tilts, tones, ['VV', 'HH'], np.roll(M, -6, 0))

with p.step('loading with questions'):
    def region(dialog):
        use, low, high = dialog.ranges['azimuth']
        use.setChecked(True), low.setText('-60'), high.setText('30')
        dialog.polarizations.setText('HH')

    def unit(dialog):
        p.text('frequency unit question', '\n'.join(label.text() for label in dialog.findChildren(QLabel)))
        dialog.unit_box.setCurrentText('MHz')

    def label(dialog):
        p.text('column labels proposed', '\n'.join(' | '.join([
            dialog.mapping.item(row, 0).text(), dialog.mapping.cellWidget(row, 1).currentText(),
            dialog.mapping.cellWidget(row, 2).text(), dialog.mapping.cellWidget(row, 3).currentText()])
            for row in range(dialog.mapping.rowCount())))
        dialog.mapping.cellWidget(3, 2).setText('HH')                       # polarization is not in the file
        dialog.mapping.cellWidget(4, 1).setCurrentText('3: level')
        dialog.magnitude_format.setCurrentText('RCS (dBsm)')
        dialog.submit_button.click()
        p.pump(lambda: dialog.job is None, what='the column import')
        p.text('column import: status', dialog.status.text())
        return dialog.result()

    answer('NativeRegionDialog', region)
    p.files.append(paths[0])
    grid, = load('region of a file', lambda: menu('dataset_load', 'region'))
    agrees('region of a file holds the chosen samples', grid, looks[4:8], tilts, tones, ['HH'], M[4:8][..., 1:])
    answer('FrequencyUnitDialog', unit)
    grid, = load('table without a frequency unit', lambda: table.files_dropped.emit([FILES['CSV in GHz']]))
    agrees('table without a frequency unit, stated as MHz', grid, AZ, EL, F, ['VV'], point_targets(AZ, EL, F, ['VV']))
    p.text('table without a frequency unit: units', json.dumps(grid.units, sort_keys=True))
    bench = point_targets(AZ, [0.], F, ['HH'])[:, 0, :, 0]
    path = write_table('bench.txt', ['freq (MHz);az (deg);level;phase (deg)'], [
        (F[k] * 1e3, AZ[i], db(bench[i, k]), degrees(bench[i, k])) for i, k in np.ndindex(bench.shape)], ';')
    p.on_dialog['TableImportDialog'] = label
    grid, = load('table with unknown columns', lambda: table.files_dropped.emit([path]))
    agrees('table with labeled columns', grid, AZ, [0.], F, ['HH'], bench[:, None, :, None])
    load('a broken file', lambda: table.files_dropped.emit([at('cut.grim')]))

with p.step('storage options'):
    def storage(memory_box, choice):
        return lambda dialog: getattr(dialog, memory_box).setCurrentIndex(getattr(dialog, memory_box).findData(choice))

    # Loading to disk and keeping results on disk must not change a sample.
    answer('LoadOptionsDialog', storage('storage', 'disk'))
    menu('dataset_load', 'Load options')
    p.text('load options: status', window.status.currentMessage())
    answer('ResultStorageDialog', storage('mode', 'disk'))
    next(a for a in window._dataset_storage_menu.actions() if 'Result storage' in a.text()).trigger()
    p.text('result storage: status', window.status.currentMessage())
    row_of['on disk'] = table.rowCount()
    grid, = load('a file to disk', lambda: table.files_dropped.emit([paths[0]]))
    p.check('a file loaded to disk keeps every bit', np.array_equal(grid.rcs, M))
    p.text('a file loaded to disk: bytes', json.dumps(dataset_storage_bytes([grid])))
    p.inputs.append(15.)
    grid, = press('Mirror to disk', 'mirror', 'on disk')
    p.text('a result kept on disk: bytes', json.dumps(dataset_storage_bytes([grid])))
    agrees('Mirror button with results on disk', grid, *CASES['Mirror'][4], ['VV', 'HH'], CASES['Mirror'][5])

    # A budget below the need of a file must ask before loading, and load it when told to go on once.
    def budget(dialog):
        dialog.budget_mode.setCurrentIndex(1), dialog.budget_gib.setValue(.01)
        dialog.storage.setCurrentIndex(0)

    answer('LoadOptionsDialog', budget)
    menu('dataset_load', 'Load options')

    def go_on(dialog):
        p.text('question about memory', '\n'.join(label.text() for label in dialog.findChildren(QLabel)[1:3]))
        dialog.once_button.click()
        return dialog.result()

    p.on_dialog['LoadOptionsDialog'] = go_on
    grid, = load('a file above the memory budget', lambda: table.files_dropped.emit([at('large.grim')]))
    p.check('a file above the memory budget loads completely', np.array_equal(grid.rcs, one, equal_nan=True))

p.finish()
