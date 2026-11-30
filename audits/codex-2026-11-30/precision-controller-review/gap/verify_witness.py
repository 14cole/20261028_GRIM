"""Fail if the public 4.4 GHz qualification, numerical separation or bit replay cannot be reproduced."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
pols=['TE','TM']
def fields(d):
    with np.load(root/d/'fields.npz') as v:return {p:v[p] for p in ['angles',*pols]}
def dist(a,b):
    assert np.array_equal(a['angles'],b['angles']) and len(a['TE'])==len(a['TM'])==180
    return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in pols}
n=fields('witness/N12a');gn=fields('witness/G26');names=['scan/B4.4','witness/original','witness/max08','witness/all08'];cand=fields(names[0]);out={}
comparisons={'two_code':dist(gn,n),'nystrom_drift':dist(fields('witness/N10a'),n),'galerkin_drift':dist(fields('witness/G18'),gn),'publication':dist(cand,n)}
unc=max(max(comparisons[name].values()) for name in ('two_code','nystrom_drift','galerkin_drift'));assert unc<.0002 and comparisons['publication']['TE']>1.e-3+unc
for d in names:
    r=json.loads((root/d/'record.json').read_text());m=r['metadata']; gate=m['mesh_convergence'];a=m['adaptive_mesh'];assert r['published'] and m['mesh_convergence_certified'] and m['quality_gate']['passed'] and a['strategy']=='submitted_p2_p3' and a['accepted_degree']==3
    z=fields(d);assert all(np.array_equal(cand[p],z[p]) for p in pols)
    out[d]=dict(policy=a['acceptance_policy'],gate={k:gate[k] for k in ['complex_rms_normalized','complex_max_normalized','rms_db','max_abs_db','phase_rms_deg','phase_max_deg']},condition=m['condition_est_max'],wall_s=r['wall_s'],peak_mib=r['peak_mib'])
assert out['witness/max08']['policy']['complex_max_limit']==.8e-3
assert all(abs(out['witness/all08']['policy'][k]-.8*v)<1.e-12 for k,v in out[names[0]]['policy'].items() if k in ('complex_max_limit','complex_rms_limit','rms_limit_db','max_abs_limit_db','phase_rms_limit_deg','phase_max_limit_deg'))
print(json.dumps(dict(evaluated=out,comparisons=comparisons,max_reference_spread=unc),indent=1))
