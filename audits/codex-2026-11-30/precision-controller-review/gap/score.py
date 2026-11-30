"""Reference envelopes, physical polarizations, full jobs, and retained pair evidence."""
from pathlib import Path
import json
import numpy as np
here=Path(__file__).resolve().parent
references={}; rows=[]
def load(path):
    with np.load(path/'fields.npz',allow_pickle=False) as v:return {k:v[k] for k in v.files}
def discrepancy(a,b):
    assert np.array_equal(a['angles'],b['angles']) and len(a['angles'])==180
    return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ('TE','TM')}
for prefix in ['fresh_0.1_3.2','fresh_0.5_3.2','fresh_1.0_3.2','twin_0.3_4','old_0.24_3']:
    root=here/'references'; n=load(root/(prefix+'_N13')); nf=load(root/(prefix+'_N10')); gf=load(root/(prefix+'_G38d8')); gc=load(root/(prefix+'_G26d8'))
    diffs={'cross':discrepancy(gf,n),'N_drift':discrepancy(nf,n),'G_drift':discrepancy(gc,gf)}
    references[prefix]={'differences':diffs,'uncertainty':max(max(v.values()) for v in diffs.values())}
for f in sorted((here/'runs').glob('*/record.json')):
    d=json.loads(f.read_text()); field=load(f.parent); prefix=f.parent.name.split('_w')[0];record=dict(job=f.parent.name,published=d['published'],reason=d.get('reason'),wall_s=d['wall_s'],peak_mib=d['peak_mib'],target=d['target'],pairs=d['steps'])
    if prefix in references:
        truth=load(here/'references'/(prefix+'_N13'));record['reference_uncertainty']=references[prefix]['uncertainty'];record['reference_admissible']=record['reference_uncertainty']<=.2*d['target']
        if d['published']:
            record['errors']=discrepancy(field,truth);record['in_target']=max(record['errors'].values())<=d['target'];record['separated_wrong']=max(record['errors'].values())>d['target']+record['reference_uncertainty']
        if '0_fine_TE' in field:
            record['first_pair_errors']={s:discrepancy(dict(angles=field['angles'],TE=field[f'0_{s}_TE'],TM=field[f'0_{s}_TM']),truth) for s in ['base','fine']}
    if d['published']:record['published_degree']=d['metadata']['polynomial_degree'];record['published_strategy']=(d['metadata'].get('adaptive_mesh') or {}).get('strategy')
    rows.append(record)
print(json.dumps(dict(references=references,jobs=rows),indent=1))
