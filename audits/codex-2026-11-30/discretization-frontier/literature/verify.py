"""Check reported broadband reflection estimates from archived raw time traces."""
from pathlib import Path
import csv
import json

import numpy as np

root=Path(__file__).resolve().parent/'results'
errs={}
for p in sorted(root.glob('slab-*.npz')):
    with np.load(p,allow_pickle=False) as d:
        t, f = d['seconds'], d['hertz']
        k = 2*np.pi*f/299792458.
        reference = (1-2.2)/(1+2.2)
        phase = np.exp(-2j*k*2.2*.012)
        exact = reference*(1-phase)/(1-reference**2*phase)
        kernel = np.exp(-2j*np.pi*f[:,None]*t[None,:])
        ref = d['vacuum_probe']
        approx = (kernel @ (d['slab_probe']-ref))/(kernel @ ref)*np.exp(2j*k*.045)
        np.testing.assert_allclose(exact,d['analytic'],atol=1e-13)
        np.testing.assert_allclose(approx,d['result'],atol=1e-13)
        er = np.max(abs(approx-exact))/np.max(abs(exact))
        row=json.loads(p.with_suffix('.json').read_text())
        assert abs(er-row['max_error_over_reference_peak'])<1e-12
        errs[row['dx_mm'],row['duration_ns']]=er
assert len(errs)==5
assert errs[.125,4.]<.0023
assert abs(errs[.25,4.]-errs[.25,2.])<1e-7
for x in (1.,.5,.25):
    assert 3.5<errs[x,4.]/errs[x/2,4.]<4.5
rows=list(csv.DictReader((root/'dispersion.csv').open()))
assert len(rows)==4320
assert len(list(csv.DictReader((root/'box.csv').open())))==15
assert max(abs(float(r['phase_error_deg_over_length'])) for r in rows if r['angle_deg']=='45')<1e-7
print('Verified 5 time histories and tabulations for 15 boxes and 4,320 frequency/grid/angle choices.')
