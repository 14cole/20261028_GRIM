"""Compare mesh-only screens with both-polarization outcomes; check frozen mesh replay."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent
out={}
for case,layers in [('wedge',(4,8)),('mixed',(4,8)),('mixed2',(4,8)),('own',(2,4)),('small',(12,))]:
 b=json.loads((root/f'preflight/{case}-L0.json').read_text())
 for layer in layers:
    id=f'{case}-L{layer}'; g=json.loads((root/f'preflight/{id}.json').read_text())
    assert set(b['rays'])==set(g['rays'])
    ratio=np.array([h/b['rays'][k] for k,h in g['rays'].items()]);coarsened=ratio>1.00001
    out[id]=dict(panels=(b['panels'],g['panels']),rays=len(ratio),coarsened=int(coarsened.sum()),median_ratio=float(np.median(ratio)),max_ratio=float(ratio.max()),all_sides_pass=not coarsened.any().item(),majority_pass=bool(coarsened.sum()<=len(ratio)/2),setup_seconds=[b['wall'],g['wall']])
for case in ['wedge','mixed','mixed2']:
  original=np.load(root/f'traced/{case}-L4/fields.npz');d=json.loads((root/f'traced/{case}-L4/run.json').read_text());data=np.load(root/f'references/claude-{case}.npz');sub=len(data['angles_deg'])//180
  for state,i in [('initial',1),('accepted',2)]:
    for mode in ['frozen','first']:
      id=f'{case}-{state}-{mode}';pa=root/f'interventions/{id}';file=pa/'fields.npz'
      if not file.exists():continue
      z=np.load(file);units=z['0_endpoints'][:,:2];old=original[f'{i}_endpoints'][:,:2]; a=z['0_endpoints'];b=original[f'{i}_endpoints'];r=json.loads((pa/'run.json').read_text());assert r['steps'][0]['p']==d['steps'][i]['p']==3
      if a.shape==b.shape: span=float(np.max(abs(a-b))); moved=int(np.sum(np.linalg.norm(a[:,:2]-b[:,:2],axis=1)>1e-10))
      else: span=None;moved=None
      result=dict(panels=[len(b),len(a)],same_ordered_owners=(bool(np.array_equal(z['0_owner'],original[f'{i}_owner'])) if a.shape==b.shape else None),max_coord_change_m=span,moved_starts=moved,fields={})
      for ch,pol in [('VV','TE'),('HH','TM')]:
        rr=data['ref_'+pol][::sub];scale=np.max(abs(rr));v=z['0_'+ch];vo=original[f'{i}_{ch}'];assert v.shape==vo.shape==rr.shape==(180,)
        err=lambda x:float(np.max(abs(x))/scale)
        result['fields'][pol]=dict(original_error=err(vo-rr),replay_error=err(v-rr),discrepancy=err(vo-v))
        if mode=='frozen':assert span is not None and span<1e-12 and err(vo-v)<1e-9 and result['same_ordered_owners']
      out[id]=result
print(json.dumps(out,indent=1))
