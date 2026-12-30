"""Serializable, Qt-free per-layer manufacturing inputs."""
from __future__ import annotations

import math

PARAMETERS = {'thickness': 'Thickness', 'eps_real': 'ε′', 'eps_imag': 'ε″',
              'mu_real': 'μ′', 'mu_imag': 'μ″', 'sheet_resistance': 'Sheet resistance'}
DISTRIBUTIONS = ('Uniform', 'Truncated normal (±3σ)')
DEFAULT_SPEC = dict(bound=0., units='%', distribution=DISTRIBUTIONS[0], group='', loading=1.)


def layer_parameters(is_sheet):
    return ('sheet_resistance',) if is_sheet else tuple(k for k in PARAMETERS if k != 'sheet_resistance')


def validate_tolerances(raw, is_sheet):
    if not isinstance(raw, dict):
        raise ValueError('Layer tolerances must be an object.')
    result = {}
    for key, value in raw.items():
        if key not in layer_parameters(is_sheet) or not isinstance(value, dict):
            raise ValueError(f'Unsupported layer tolerance: {key}.')
        spec = {**DEFAULT_SPEC, **value}
        if isinstance(spec['bound'], bool) or isinstance(spec['loading'], bool) or not isinstance(spec['group'], str):
            raise ValueError(f'{PARAMETERS[key]}: bound and loading must be numeric, and group must be text.')
        try:
            spec['bound'], spec['loading'] = float(spec['bound']), float(spec['loading'])
        except (TypeError, ValueError):
            raise ValueError(f'{PARAMETERS[key]}: bound and loading must be numeric.') from None
        if not math.isfinite(spec['bound']) or spec['bound'] < 0:
            raise ValueError(f'{PARAMETERS[key]}: bound must be finite and nonnegative.')
        if not math.isfinite(spec['loading']) or not -1 <= spec['loading'] <= 1:
            raise ValueError('Group loading must be between −1 and 1.')
        if spec['units'] not in ('%', 'Absolute') or spec['distribution'] not in DISTRIBUTIONS:
            raise ValueError(f'{PARAMETERS[key]}: invalid units or distribution.')
        spec['group'] = spec['group'].strip()
        if len(spec['group']) > 80:
            raise ValueError('Group names must have at most 80 characters.')
        result[key] = {k: spec[k] for k in DEFAULT_SPEC}
    return result


class StopToleranceAnalysis(Exception):
    """A requested stop; no partial study is published."""
