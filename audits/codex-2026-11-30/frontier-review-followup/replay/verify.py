"""Check headline fields and the scope of the controller and resource conclusions."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent/'results'
audit=json.loads((root/'recomputed.json').read_text())
assert len(audit['corner_replay'])==34 and len(audit['gridpairs'])==14
assert audit['counts_excluding_overlap']['tmap 1e-4 correct']==5
assert audit['counts_excluding_overlap']['ghost 1e-3 correct']==6
assert audit['counts_excluding_overlap']['codex 1e-4 refused']==6
j=audit['controller']['twin']
assert max(j['change'].values())<.0005<.001<j['fine_error']['TE'] and j['coarse_error']['TE']<j['fine_error']['TE']
assert all(row['level']['coarse_normalization']==row['level']['fine_normalization'] for case in audit['separated'].values() for k,row in case['rows'].items() if k.startswith('codex_'))
records=json.loads((root/'fresh/checks.json').read_text())
assert [r['accepted'] for r in records]==[True,False]
assert max(v for r in records for v in r['max_delta_by_level'].values())<3e-14
ids=json.loads((root/'lookup/checks.json').read_text())
assert ids['group_controls']['rep3_permutations']==dict(distinct=1,orders_verified=6)
assert ids['group_controls']['mix5_permutations']==dict(distinct=3,orders_verified=120)
assert all(ids['group_controls'][key]==[0,1] for key in ('one_ulp_vertex_perturbation','different_medium','rotated'))
for case in ('rep3-L8-s12','rep3-L12-s24','mix5-L12-s24'):
    with np.load(root/f'lookup/{case}-old.npz') as a,np.load(root/f'lookup/{case}-translation.npz') as b:
        assert all(np.max(abs(a[p]-b[p]))<1e-13*np.max(abs(a[p])) for p in ('TE','TM'))
j=json.loads((root/'eigen.json').read_text())
got=j['held']['quadratic_extrapolation'][0]
assert abs(got/4.347601666-1)<2e-5 and j['held']['quadratic_extrapolation'][1]>5.3
assert len(j['rectangle']['analytic_GHz'])==3
print("Raw fields, costs, counts, translation membership and interior eigenmode: checks passed.")
