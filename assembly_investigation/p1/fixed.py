"""Assembly fixed-in-place adapter and synthetic round-trip test.

Inputs and outputs in sqrt(sigma) units (m), retaining the complex phase of F
for exp(+jwt). All files use the same origin, axes and monostatic basis.
The VH channel is set to zero and excluded from physical comparisons.
"""
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from GRIM_Backend.assembly.headless import Vehicle, load_service

load_service()
from ghost_backend.assembly.components import (
    COMPONENT_AMPLITUDE_CONVENTION,
    COMPONENT_COMPLEX_FIELD_DOMAIN,
    COMPONENT_PHASE_REFERENCE,
)
from ghost_backend.assembly.fields import _load_grim
from ghost_backend.io.grim import _save_grim_npz

SCALE = np.sqrt(4 * np.pi)


def write(path, f, az, data, delta=False):
    """Same field convention as assembly/calculation/import_3d_reference.py."""
    field = np.zeros((len(az), 1, len(f), 3), complex)
    field[:, 0, :, :2] = np.asarray(data, complex).transpose(2, 0, 1) / SCALE
    payload = dict(
        azimuths=np.asarray(az, float),
        elevations=np.array([0.]),
        frequencies=np.asarray(f, float),
        polarizations=np.array(['VV', 'HH', 'VH']),
        rcs_power=(4 * np.pi * abs(field)**2).astype(np.float32),
        rcs_phase=np.angle(field).astype(np.float32),
        rcs_domain='power_phase',
        power_domain='linear_rcs',
        units=json.dumps(dict(azimuth='deg', elevation='deg', frequency='GHz',
                              rcs_log_unit='dBsm', rcs_linear_quantity='sigma_3d')),
        phase_reference=COMPONENT_PHASE_REFERENCE,
        amplitude_convention=COMPONENT_AMPLITUDE_CONVENTION,
        complex_field_domain=COMPONENT_COMPLEX_FIELD_DOMAIN,
        raw_complex_amplitude_preserved=True,
        rcs_amp_real=field.real,
        rcs_amp_imag=field.imag,
        combine_role='coherent',
    )
    if delta:
        payload['assembly_response_role'] = 'features_only_delta'
    return Path(_save_grim_npz(payload, str(path)))


def build(f, az, body, *parts):
    """Build with GRIM. GHz, deg, elevation 0. Fields (nf, 2 [VV,HH], naz).
    Each part is an already subtracted, in-place response on the same grid.
    """
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        vehicle = Vehicle(write(root / 'body.grim', f, az, body))
        for i, delta in enumerate(parts):
            path = write(root / f'delta{i}.grim', f, az, delta, delta=True)
            vehicle.add_3d_part(path)
        result = vehicle.build(root / 'combined.grim')
        d = _load_grim(str(result.output_path))
        np.testing.assert_allclose(d['azimuths'], az, atol=1e-6)
        np.testing.assert_allclose(d['frequencies'], f)
        np.testing.assert_array_equal(d['elevations'], [0.])
        np.testing.assert_array_equal(d['polarizations'], ['VV', 'HH', 'VH'])
        field = d['_amp'] * SCALE
        np.testing.assert_allclose(abs(field)**2, d['rcs_power'], rtol=2e-6, atol=1e-30)
        return field[:, 0, :, :2].transpose(1, 2, 0)


if __name__ == '__main__':
    rng = np.random.default_rng(81)
    f = np.array([0.75, 1.2, 3.7])
    for az in [np.arange(-180, 180), np.arange(360), np.array([-75., -4., 25., 91.])]:
        shape = (4, len(f), 2, len(az))
        data = rng.normal(size=shape) + 1j * rng.normal(size=shape)
        data[1:] *= .2
        for n in [1, 3]:
            expected = data[:n+1].sum(axis=0)
            got = build(f, az, *data[:n+1])
            print(az[0], az[-1], n, np.max(abs(got - expected)))
            np.testing.assert_allclose(got, expected, rtol=2e-6, atol=1e-7)
