"""Restore two auxiliary columns in the first trial copies from the original GRIM exports."""
import cmath, json, math
from pathlib import Path
import numpy as np
for f in sorted((Path(__file__).resolve().parent/'results').glob('*.npz')):
    with np.load(f) as z:
        a=dict(z)
    if all(np.isfinite(a['table_'+p]).all() for p in ('VV','HH')):
        continue
    with np.load(f.with_suffix('.grim'),allow_pickle=False) as z:
        d=json.loads(str(z['solver_metadata_json']))['sample_diagnostics']
    for p in ('VV','HH'):
        table=a['table_'+p]
        truth=sorted([v for v in d if v['polarization']==p],key=lambda v:v['theta_inc_deg'])
        np.testing.assert_array_equal(table[:,1],[v['theta_inc_deg'] for v in truth])
        table[:,7]=[math.degrees(cmath.phase(x)) for x in a[p]]
        table[:,8]=[v['linear_residual'] for v in truth]
        assert np.isfinite(table).all()
    np.savez_compressed(f,**a)
