"""Check the saved replay, geometric diagnostics and strict test outcomes offline."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
base=Path(__file__).resolve().parent
out=base/'evidence'
levels=pd.read_csv(out/'levels.csv')
assert len(levels)==7776
for which in ['submission','trial']:
    a=levels[which+'_dBsm']
    b=levels[which+'_batch_dBsm']
    assert (b-a).abs().max()<=1.e-6
    stat=json.loads((out/('strict' if which=='submission' else 'strict_trial')/'observations.json').read_text())['status']
    assert len(stat)==15 and list(stat.values()).count('FAIL')==6 and stat['Frequency.test_joint']=='PASS'
    t=pd.read_csv(out/(which+'_contact.csv'))
    assert len(t)==17 and t.expected_contact.sum()==10
    assert sum(t.expected_contact!=t.hit)==(9 if which=='submission' else 1)
    assert not ((~t.expected_contact)&t.hit).any()
    fresh=~t.case.str.startswith(('pilot','between'))
    assert sum(t[fresh].expected_contact!=t[fresh].hit)==(7 if which=='submission' else 0)
    if which=='trial':np.testing.assert_array_equal(t.hit,t.covered_at_cutoff)
q=levels[levels.suite!='fresh']
assert len(q)==5616
np.testing.assert_allclose(q.trial_dBsm,q.round4_dBsm,rtol=0,atol=1e-8)
assert sum(q.submission_minus_round4_dB.abs()>3)==99
assert levels[levels.suite=='fresh'].trial_minus_submission_dB.abs().max()<3
print('Verified 7,776 comparisons. Baseline and trial are both repeatable here. Missed contact decisions fell from nine to one.')
