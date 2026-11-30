"""Recompute all retained pair changes and independent errors; check exported fields."""
from pathlib import Path
import json
import numpy as np
from analyze import build

root = Path(__file__).resolve().parent
rows = build()
solves = 0
accepted = 0
failures = []
for name, row in rows.items():
    path = root/'results'/name
    record = json.loads((path/'record.json').read_text())
    with np.load(path/'fields.npz') as z:
        np.testing.assert_array_equal(z['angles'], np.arange(0,360,2))
        for key in z.files:
            assert np.isfinite(z[key]).all(), (name, key)
        if record['accepted']:
            accepted += 1
            assert record['meta']['quality_gate']['passed'] and record['meta']['mesh_convergence_certified']
            with np.load(path/'output.grim') as out:
                for i,pol in enumerate(out['polarizations']):
                    np.testing.assert_array_equal(out['rcs_complex'][:,0,0,i], z[{'VV':'TE','HH':'TM'}[pol]])
            tol = record['policy']['complex_max_limit']
            peak = row['ref_primary']
            if peak:
                for pol in ('TE', 'TM'):
                    refs = row['errors']; drift = max(s[pol] for s in row['reference_spread'].values())
                    if len(refs)>=3 and min(e[pol] for e in refs.values()) > tol+drift:
                        failures.append((name, pol, min(e[pol] for e in refs.values()), max(e[pol] for e in refs.values()), drift))
                        break
    solves += 1
    if name.endswith('-direct'):
        with np.load(path/'fields.npz') as actual, np.load(path.with_name(name.removesuffix('-direct'))/'fields.npz') as observed:
            for pol in ('TE','TM'): np.testing.assert_array_equal(actual[pol],observed[pol])
print(f'{solves} records, {accepted} successful certified exports, {len(failures)} detected misses beyond reference drift across all policy variants and repeats.')
for miss in failures: print(*miss)
