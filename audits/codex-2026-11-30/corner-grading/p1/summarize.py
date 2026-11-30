"""Recompute peak-normalized complex-field differences and check the reported outcomes."""
import json
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).resolve().parent / 'results'


def compare(test, reference):
    with np.load(RESULTS / f'{test}.npz') as a, np.load(RESULTS / f'{reference}.npz') as b:
        assert len(a['angles']) == 180 and np.array_equal(a['angles'], b['angles'])
        metrics = {}
        for pol in ('TE', 'TM'):
            delta = np.abs(a[pol] - b[pol])
            index = int(delta.argmax())
            metrics[pol] = {
                'max_delta_over_reference_peak': float(delta[index] / np.max(np.abs(b[pol]))),
                'max_absolute': float(delta[index]), 'angle_deg': int(a['angles'][index]),
                'bitwise_equal': a[pol].tobytes() == b[pol].tobytes(),
            }
        return {'test': test, 'reference': reference, 'channels': metrics}


cases = {'own_17': 'own-oracle', 'wedge-2_5-0_17': 'wedge25-oracle',
         'wedge-15-0_17': 'wedge15-oracle', 'notch-primitive-n0': 'notch-oracle'}
oracles = [compare(f'{name}-p1-fixed', oracle) for name, oracle in cases.items()]
controls = [compare(f'{name}-p1-fixed', f'{name}-p1-main') for name in
            ('own-uniform', 'wedge-2_5-0_5', 'notch-grid')]
degrees = [compare(f'{name}-p{p}-{version}', f'{name}-p3-main')
           for name in list(cases)[:3] for p, version in ((1, 'fixed'), (2, 'main'))]
public = [compare('regular-fixed-compressed', 'regular-fixed-dense'),
          compare('regular-fixed-stock', 'notch-ref-p3-main')]

assert max(row['channels'][pol]['max_delta_over_reference_peak'] for row in oracles
           for pol in ('TE', 'TM')) < 1.e-12
assert max(row['channels'][pol]['max_delta_over_reference_peak'] for row in controls
           for pol in ('TE', 'TM')) < 1.e-13
for case in cases:
    assert json.loads((RESULTS / f'{case}-p1-main.host.json').read_text())['timeout']
for route in ('stock', 'compressed', 'dense'):
    assert json.loads((RESULTS / f'regular-main-{route}.host.json').read_text())['timed_out']
    assert json.loads((RESULTS / f'regular-fixed-{route}.json').read_text())['quality']['passed']

regression = {}
for version in ('main', 'fixed'):
    rows = json.loads((RESULTS / f'reg-{version}.json').read_text())
    passed = [row for row in rows if row['result'] == 'passed']
    assert all(row['native_calls'] > 0 for row in rows if row['mode'] == 'native')
    regression[version] = {'passed': len(passed), 'total': len(rows),
                           'max_abs_error_on_passed': max(max(r['abs_errors']) for r in passed)}
assert regression['main']['passed'] == 6 and regression['fixed']['passed'] == 18
records = dict(same_mesh=oracles, benign_controls=controls, same_geometry_P3=degrees,
               public_routes=public, pair_regression=regression)
(RESULTS / 'summary.json').write_text(json.dumps(records, indent=2) + '\n')
print('Verified 15 complex-field comparisons, 18 pair cases per version, and public route outcomes.')
