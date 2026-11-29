"""Audit the numeric fields actually written into shipping and matched exports."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent
ex=ma=0
for f in sorted((root/'results').glob('*.npz')):
    with np.load(f) as z, np.load(f.with_suffix('.grim'),allow_pickle=False) as g:
        np.testing.assert_array_equal(z['angles_deg'],g['azimuths'])
        for i,p in enumerate(g['polarizations']):
            v=z['table_'+p]
            np.testing.assert_array_equal(v[:,5]+1j*v[:,6],g['rcs_complex'][:,0,0,i])
            np.testing.assert_array_equal(z[p],z[{'VV':'TE','HH':'TM'}[p]])
            d=sorted((row for row in json.loads(str(g['solver_metadata_json']))['sample_diagnostics'] if row['polarization']==p), key=lambda r:r['theta_inc_deg'])
            np.testing.assert_array_equal(v[:,8],[r['linear_residual'] for r in d])
            assert np.isfinite(v).all() and (v[:,8]>=0).all()
    ex+=1
for f in sorted((root/'matched').glob('*/s*.grim')):
    with np.load(f.with_suffix('.npz')) as z, np.load(f,allow_pickle=False) as g:
        np.testing.assert_array_equal(z['angles_deg'],g['azimuths'])
        for i,p in enumerate(g['polarizations']):
            np.testing.assert_array_equal(z[{'VV':'TE','HH':'TM'}[p]],g['rcs_complex'][:,0,0,i])
    ma+=1
print('Verified',ex,'certified output exports,',ma,'matched threshold exports.')
