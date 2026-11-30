"""Recompute the twin classifications from Claude’s stored angular fields."""
from collections import Counter
from itertools import product
import json
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
POLS = ('TE', 'TM')


def error(field, reference):
    assert field.shape == reference.shape == (180,)
    assert np.isfinite(field).all() and np.isfinite(reference).all()
    return float(np.max(np.abs(field - reference)) / np.max(np.abs(reference)))


def main():
    upstream = HERE / 'upstream/results'
    rows = json.loads((upstream / 'twin_check.json').read_text())
    configs = list(product((4.2, 4.3, 4.4, 4.5), (16, 20, 24),
                           (('S', 1.), ('A', 1.), ('B', 1.), ('B', .8))))
    assert [(r['ghz'], r['ppw'], (r['route'], r['gate_scale'])) for r in rows] == configs
    counts = {str(route): Counter() for _, _, route in configs}
    pubs = []
    cross = {}
    with np.load(upstream / 'twin_fields.npz', allow_pickle=False) as z:
        assert np.array_equal(z['angles_deg'], np.arange(0, 360, 2))
        used = {'angles_deg'} | {f'ref_{f}_{p}' for f in (4.2, 4.3, 4.4, 4.5) for p in POLS}
        for r in rows:
            f, ppw, route, scale = (r[k] for k in ('ghz', 'ppw', 'route', 'gate_scale'))
            subcounts = counts[str((route, scale))]
            if not r['published']:
                assert r['outcome'] == 'refused' and r['refusal']
                subcounts['refused'] += 1
                continue
            errs = {}
            for p in POLS:
                key = f'{route}{scale}_{f}_{ppw}_{p}'
                used.add(key)
                errs[p] = error(z[key], z[f'ref_{f}_{p}'])
                assert np.isclose(errs[p], r['error'][p], rtol=1e-13, atol=1e-16)
                if route == 'B' and scale == .8:
                    assert np.array_equal(z[key], z[f'B1.0_{f}_{ppw}_{p}'])
            target = r['target']
            u = r['reference_uncertainty']
            if any(errs[p] - u[p] > target for p in POLS):
                verdict = 'wrong'
            elif all(errs[p] + u[p] <= target for p in POLS):
                verdict = 'correct'
            else:
                verdict = 'undecided'
            assert verdict == r['outcome']
            subcounts[verdict] += 1
            pubs.append(dict(ghz=f, ppw=ppw, route=route, scale=scale, verdict=verdict,
                             errors=errs, change=r['change'], reference_uncertainty=u,
                             te_ratio=errs['TE']/r['change']['TE']))
        assert set(z.files) == used
        for label in ('galerkin', 'nystrom', 'published'):
            with np.load(HERE / 'prior' / (label + '.npz'), allow_pickle=False) as prior:
                assert np.array_equal(z['angles_deg'], prior['angles'])
                key = 'B1.0_4.4_20_' if label == 'published' else 'ref_4.4_'
                cross[label] = {p: error(prior[p], z[key + p]) for p in POLS}
    r = next(p for p in pubs if p['route'] == 'B' and p['scale'] == 1. and p['ghz'] == 4.4)
    witness = json.loads((HERE / 'prior/gates.json').read_text())['evaluated']['witness/original']
    names = {'complex_rms_normalized': 'complex_rms_limit', 'complex_max_normalized': 'complex_max_limit',
             'rms_db': 'rms_limit_db', 'max_abs_db': 'max_abs_limit_db',
             'phase_rms_deg': 'phase_rms_limit_deg', 'phase_max_deg': 'phase_max_limit_deg'}
    floors = {k: witness['gate'][k] / witness['policy'][v] for k, v in names.items()}
    assert max(floors, key=floors.get) == 'complex_max_normalized'
    print(json.dumps(dict(counts=counts, publications=pubs, source_field_comparisons=cross,
                          cutoff_for_this_case=r['change']['TE']/1e-3,
                          reciprocal_of_single_case_ratio=1/r['te_ratio'],
                          per_metric_fraction_of_limits=floors), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
