"""Dispatch synthetic installed 3-D response differences through GRIM Assembly.

Run from the GRIM root with repository dependencies on Python 3.11.
python bridge.py input.npz output.npz [new_folder_for_native_files]

Input archive keys:
  az, el, freq    1-D ascending axes in deg, deg, GHz
  models          scalar JSON object e.g. {"case":["W","WI","W","E","B"]}
  W, WI, E, B     complex raw F in meters, shape (n_az,n_el,n_freq,3)
Here case is W + (WI-W) + (E-B). The earth basis uses downward V and
right-handed spherical H for both transmitter and receiver. The vector d
points toward the radar, with azimuth from +x toward +y and elevation above
the xy plane. All inputs must use the same phase origin and exp(+jwt).
The result NPZ stores the exact complex samples read from each new GRIM
output, keyed by case name, plus az, el, freq. Stdout is JSON lines.
"""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

import numpy as np

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / 'tools' / 'GHOST')]
from GRIM_Backend.assembly.headless import Vehicle


def native(path, axes, field, source_keys):
    """Write current native complex data without borrowing a solver's metadata."""
    az, el, freq = axes
    tags = dict(
        grim_format_version=2, storage_kind='complex', storage_domain='raw_field',
        rcs_domain='power_phase', power_domain='linear_rcs',
        raw_complex_amplitude_preserved=True,
        phase_reference=('origin=(0,0,0) vehicle frame, convention=exp(+jwt), '
                         'radar earth-frame V/H monostatic amplitude'),
        time_convention='exp(+jwt)',
        complex_field_domain='coherent_radar_frame_far_field_amplitude',
        amplitude_convention='F physical far-field amplitude; sigma_3d=4*pi*|F|^2',
        combine_role='coherent', polarization_basis='earth V/H',
        assembly_angular_coordinate_contract='ghost.radar-azimuth-elevation.coming-from.deg.v1',
        history='External 3-D monostatic field | axis_az=90 axis_el=0 roll=0',
        units=json.dumps(dict(azimuth='deg', elevation='deg', frequency='GHz',
                              angular_coordinate_system='conic',
                              rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')),
        verification_source_keys_json=json.dumps(source_keys))
    if len(source_keys) == 2:
        tags['coherent_sample_qa_json'] = json.dumps(
            dict(operation='coherent-subtract', inputs=list(source_keys)))
    with path.open('xb') as stream:
        np.savez(stream, azimuths=az, elevations=el, frequencies=freq,
                 polarizations=['VV', 'HH', 'VH'], rcs_complex=field, **tags)
    return path


def readback(path, axes):
    with np.load(path, allow_pickle=False) as z:
        for key, expected in zip(('azimuths', 'elevations', 'frequencies', 'polarizations'),
                                 (*axes, ['VV','HH','VH'])):
            if not np.array_equal(z[key], expected):
                raise ValueError('Assembly changed ' + key)
        if str(z['storage_domain']) != 'raw_field' or str(z['polarization_basis']) != 'earth V/H':
            raise ValueError('Unexpected output convention')
        result = z['rcs_complex'].copy()
        if not np.all(np.isfinite(result)):
            raise ValueError('Nonfinite Assembly output')
    return result


def run(directory, data):
    directory.mkdir(exist_ok=True, parents=True)
    result = {key: np.asarray(data[key], float) for key in ['az', 'el', 'freq']}
    axes = tuple(result.values())
    for a in axes:
        if a.ndim != 1 or a.size == 0 or not np.isfinite(a).all() or not (np.diff(a) > 0).all():
            raise ValueError('Axes must be finite, 1-D and strictly ascending.')
    models = json.loads(data['models'].item())
    if not isinstance(models, dict) or not models:
        raise ValueError('models must be a nonempty JSON object.')
    cache = {}

    def fetch(key):
        if key not in cache:
            field = data[key]
            if field.dtype.kind != 'c' or field.shape != tuple(map(len, axes)) + (3,):
                raise ValueError(f'{key} must be complex with shape (n_az, n_el, n_freq, 3).')
            if not np.isfinite(field).all():
                raise ValueError(f'Nonfinite field in {key}')
            cache[key] = np.asarray(field, complex)
        return cache[key]

    files = {}

    def component(keys, field):
        if keys not in files:
            files[keys] = native(directory / f'field{len(files):04d}.grim', axes, field, keys)
        return files[keys]

    for j, (name, keys) in enumerate(models.items()):
        start = time.perf_counter()
        if (name in result or name in ['file', 'allow_pickle'] or not isinstance(keys, list)
                or len(keys) % 2 != 1 or not all(isinstance(k, str) for k in keys)):
            raise ValueError(f'Invalid model {name}')
        body = fetch(keys[0])
        vehicle = Vehicle(component((keys[0],), body), units='meters')
        terms = list(zip(keys[1::2], keys[2::2])) or [(keys[0], keys[0])]
        reference = body.copy()
        for i, (a, b) in enumerate(terms):
            delta = fetch(a) - fetch(b)
            reference += delta
            vehicle.add_3d_part(component((a, b), delta), name=f'Difference {i+1}')
        build = vehicle.build(directory / f'vehicle{j:04d}.grim')
        actual = readback(build.output_path, axes)
        error = np.abs(actual-reference)
        baseline = max(float(np.abs(reference).max()), np.finfo(float).tiny)
        check = dict(model=name, index=j, input_keys=keys, samples=actual.size,
                     max_abs_field_error_m=float(error.max()),
                     max_abs_field_error_over_peak=float(error.max()) / baseline,
                     elapsed_s=time.perf_counter()-start,
                     warnings=list(build.plan.validation_warnings),
                     notes=list(build.plan.record_notes))
        print(json.dumps(check), flush=True)
        result[name] = actual
    if directory:
        (directory / 'index.json').write_text(json.dumps(dict(
            inputs={path.name:list(keys) for keys,path in files.items()},
            predictions={f'vehicle{j:04d}.grim':name for j,name in enumerate(models)}
        ), indent=2), encoding='utf-8')
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('native', type=Path, nargs='?', help='New directory for native files')
    args = cli.parse_args()
    if args.output.exists():
        cli.error('Use a new output NPZ file.')
    with np.load(args.input, allow_pickle=False) as data:
        if args.native is None:
            with TemporaryDirectory() as d:
                result = run(Path(d), data)
        else:
            args.native.mkdir(parents=True, exist_ok=False)
            result = run(args.native.resolve(), data)
    with args.output.open('xb') as stream:
        np.savez(stream, **result)


if __name__ == '__main__':
    main()
