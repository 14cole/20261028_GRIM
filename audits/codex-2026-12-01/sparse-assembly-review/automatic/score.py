"""Score whole angular fields, both Automatic rungs, the bad-list intervention and the independent controls."""
from pathlib import Path
import json
import numpy as np
here=Path(__file__).resolve().parent;results=here/'results';src=here.parent/'claude/audits/claude-2026-12-01/sparse-assembly/results'
def load(path):
    with np.load(path) as b:
        if 'angles' in b:np.testing.assert_array_equal(b['angles'],np.arange(0.,360.,2.))
        o={k:b[k] for k in ('TE','TM')}
    assert all(v.shape==(180,) and np.iscomplexobj(v) and np.isfinite(v).all() for v in o.values())
    return o
def diff(x,y):return {k:float(max(abs(x[k]-y[k]))/max(abs(y[k]))) for k in x}
recs={k:json.loads((results/(k+'.json')).read_text()) for k in ('shipping','nested','dense','substitute')}
out={}
for j,n in enumerate([3501,5247]):
    fields={k:load(results/f'{k}-rung-{j}.npz') for k in recs}
    ops={k:recs[k]['operators'][j] for k in ['shipping','nested','substitute']}
    assert all(r['physical_mesh']==ops['shipping']['physical_mesh'] for r in ops.values())
    assert all(recs[k]['rungs'][j]['unknowns']==n and recs[k]['rungs'][j]['degree']==j+2 for k in recs)
    row=dict(n=n,p=2+j,panels=recs['shipping']['rungs'][j]['panels'],mesh_fingerprint=ops['nested']['physical_mesh'],vs_dense={k:diff(f,fields['dense']) for k,f in fields.items()},vs_shipping={k:diff(f,fields['shipping']) for k,f in fields.items()},operators={})
    for k in ['nested','shipping']:
        q=ops[k];t=q['complete_far'];data=np.load(results/(k+'-rows-'+str(n)+'.npz'))['normalized_far_row_errors']
        np.testing.assert_allclose(data.max(axis=2),t['aggregate'],rtol=1e-14,atol=0)
        row['operators'][k]=dict(n_lists=len(t['blocks']),aggregate=t['aggregate'],bad=[b for b in t['blocks'] if max(max(z) for z in b['max_error'])>1e-11],sampled_scaled=q['scaled_sampled_row_error'],sampled_phys=q['sampled_row_error'])
    assert ops['substitute']['intervention']['clusters']==[9] and [b['cluster'] for b in row['operators']['nested']['bad']]==[9]
    assert not row['operators']['shipping']['bad']
    allprobes=json.loads((results/f'prospective-{n}.json').read_text())
    row['screening']={k:dict(raw=[b['cluster'] for b in allprobes if b['k']==k and max(q[0] for q in b['statistics'])>1],estimated=[b['cluster'] for b in allprobes if b['k']==k and max(q[1] for q in b['statistics'])>1],entries=sum(b['m']*k for b in allprobes if b['k']==k)) for k in [8,32]}
    out[str(n)]=row
out['published']={}
for k in recs:
    f=load(results/(k+'.npz'))
    out['published'][k]=dict(backend=recs[k]['metadata']['linear_backend'],certified=recs[k]['metadata']['mesh_convergence_certified'],vs_ref={n:diff(f,load(src/(n+'.npz'))) for n in ['ref_p3_8','ref_ny']},vs_archive=(diff(f,load(src/('auto_mixed24_'+k+'.npz'))) if k in ('shipping','nested') else None),instrumented_s=recs[k]['instrumented_s'],peak_process_mib=recs[k]['peak_process_mib'])
(here/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
for n in ['3501','5247']: print(n, out[n]['vs_dense'],out[n]['screening'])
