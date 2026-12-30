"""Offline checks of the submitted code and both proposed diffs."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
base=Path(__file__).resolve().parent
out=base/'evidence'
def get(name):return pd.read_csv(out/(name+'.csv'))
levels=get('levels')
for suite,shifts,miss in [('base',70,0),('selected',180,6)]:
    x=levels[levels.suite==suite]
    assert len(x)==864
    assert sum(x.submission_dB.abs()>1.e-6)==shifts and sum(x.submission_dB.abs()>3.)==miss
    for mode in ['submission','independent','both']:
        np.testing.assert_allclose(x[mode+'_dBsm']-x.standalone_dBsm,x[mode+'_dB'],atol=1.e-8,rtol=0)
    assert x.independent_dB.abs().max()<=1.e-6 and x.both_dB.abs().max()<=1.e-6
assert len(get('rays'))==1 and sum(get('standalone').delta_dB.abs()>3.)==0
assert len(get('search'))==202 and sum(get('search').delta_dB.abs()>3.)==12
x=get('cross_levels')
prior=pd.read_csv(base.parent/'R3/evidence/levels.csv')
assert len(x)==len(prior)==7776 and x.delta_dB.abs().max()<=1.e-6
for key in ['case','triangles','GHz','az_deg','el_deg','pol']:
    np.testing.assert_array_equal(x[key],prior[key])
print('Standalone difference over R3',abs(x.standalone_dBsm-prior.trial_dBsm).max())
stat=json.loads((out/'strict/observations.json').read_text())['status']
assert len(stat)==15 and list(stat.values()).count('FAIL')==6 and stat['Frequency.test_joint']=='PASS'
print('Both patches retained all 7,776 R3 frequency checks and remove all 250 new shifts including six over 3 dB.')
