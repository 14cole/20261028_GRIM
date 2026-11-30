"""Recompute channel errors against independently refined reference meshes."""
from pathlib import Path
import json
from statistics import median
import numpy as np
root=Path(__file__).resolve().parent
def peak_error(a,b):
    assert len(a)==len(b)==180 and np.isfinite(a).all() and np.isfinite(b).all()
    return float(np.max(abs(a-b))/np.max(abs(b)))
def key(scene,n,r,p,route='dense',rep=0):
    return root/'results'/f'{scene}-n{n}-r{r:.2f}-p{p}-{route}-{rep}.npz'
def reads(path):
    with np.load(path) as z:
        assert np.array_equal(z['angles'],np.arange(0,360,2))
        return {k:z[k] for k in ('TE','TM')}
data={}
for shape in ('junction','thin','gap'):
    refs=[(80,3),(48,3),(48,2) if shape=='junction' else (80,2)]
    reference={f'{n}p{p}':reads(key(shape,n,1,p)) for n,p in refs}
    primary=reference['80p3']
    row=dict(references={name:{k:peak_error(b[k],primary[k]) for k in primary} for name,b in reference.items()},runs=[])
    data[shape]=row
    for file in sorted((root/'results').glob(shape+'*.json')):
        d=json.loads(file.read_text())
        record={k:d[k] for k in ('scene','count','ratio','order','backend','rep','passed','wall','rss','min_length')}
        record['stem']=file.stem
        if not d['passed']:
            record['error']=d['error'];row['runs'].append(record);continue
        record['unknowns']=d['unknowns'];record['panels']=d['panels']
        m=d['metadata']; c=m['channel_metadata']
        record['condition']={pol:c[label]['condition_est_max'] for pol,label in [('TE','VV'),('TM','HH')]}
        record['real_min_m']=min(c[z]['panel_length_min_m'] for z in ('VV','HH'))
        record['relative_residual_max']=m['residual_norm_max']
        record['thin_approx']=any(bool(v) for v in m['thin_layer'].values())
        fields=reads(file.with_suffix('.npz'))
        record['errors']={name:{k:peak_error(fields[k],b[k]) for k in ('TE','TM')} for name,b in reference.items()}
        record['max_error']=max(e for a in record['errors'].values() for e in a.values())
        h=[]
        for fac in m['compressed_factors']:
            op=fac.get('compressed',{})
            h.append({k:op[k] for k in ('unknowns','compression','method','tiles','compressed_tiles','retained_bytes','max_rank','mean_rank','near_rows','interaction_lists','dense_interaction_lists','coefficient_fraction','dense_equivalent_bytes') if k in op})
        record['operators']=h
        row['runs'].append(record)
print(json.dumps(data,indent=2,allow_nan=False))
