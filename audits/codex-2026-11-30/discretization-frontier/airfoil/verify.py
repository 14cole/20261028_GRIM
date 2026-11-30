"""Recompute angle, phase and zero-contrast comparisons from the research package."""
import json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
checked=0
for record in sorted(here.glob('matrix/*/run.json')):
    row=json.loads(record.read_text());f=row['ghz']
    with np.load(record.parent/'fields.npz') as obs:
        if f==2.5:
            with np.load(here.parent/'fdfd/refs/asymmetric_s128.npz') as z:
                expected={p:z[p] for p in ('TE','TM')};angles=z['angles_deg']
            with np.load(here.parent/'fdfd/suite/asymmetric-36-fitted-0.43/fields.npz') as convex:
                assert max(np.max(abs(obs[p]-convex[p]))/np.max(abs(convex[p])) for p in expected)<1e-10
        else:
            with np.load(here/'refs'/f'airfoil{int(f)}.grim',allow_pickle=False) as z:
                assert list(z['polarizations'])==['VV','HH']
                expected={p:z['rcs_complex'][:,0,0,i] for i,p in enumerate(('TE','TM'))};angles=z['azimuths']
            assert row['sides_checked']==700
        assert np.array_equal(angles,obs['angles'])
        for p,e in expected.items():
            err=np.max(abs(obs[p]-e))/np.max(abs(e))
            assert np.isclose(err,row['channels'][p]['error_to_shipping'],rtol=1e-12)
        checked+=1
print(checked,'stored raw field exports checked')
