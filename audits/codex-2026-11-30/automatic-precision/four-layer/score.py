"""Reconstruct reference-field errors, geometry guard and convergence history."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent

def rays(z,step):
    ends=z[f'{step}_endpoints'].reshape(-1,2,2); flags=z[f'{step}_corner']; owners=z[f'{step}_owner']; out={}
    for e,b,owner in zip(ends,flags,owners):
        for k in range(2):
            if b[k]:
                vec=e[1-k]-e[k];length=np.linalg.norm(vec)
                key=(owner,tuple(np.round(e[k],8)),tuple(np.round(vec/length,6)))
                assert key not in out
                out[key]=length
    return out

def steps(pa,ref,bline=None):
    d=json.loads((pa/'run.json').read_text());z=np.load(pa/'fields.npz'); rows=[]
    for i,s in enumerate(d['steps']):
        e=dict(s);e.pop('refine',None)
        e['err']={c:float(np.max(abs(ref[b]-z[f'{i}_{c}']))/np.max(abs(ref[b]))) for c,b in [('VV','TE'),('HH','TM')]}
        rays_here=rays(z,i) if f"{i}_endpoints" in z else {}; lengths=np.array(list(rays_here.values()))
        if len(lengths): e['corner_adjacent_mm'] = (1000*np.percentile(lengths,[0,50,100])).tolist()
        if bline is not None:
            assert rays_here.keys()==bline.keys()
            ratios=np.array([v/bline[k] for k,v in rays_here.items()]); e['rays_coarser']=int(sum(ratios>1.00001));e['n_rays']=len(ratios);e['worst_ratio']=float(max(ratios))
        rows.append(e)
    return dict(status=d['status'],wall=d['wall'],rss=d['peak_mib'],gates=[{'change':g['manual_peak'],'pass':g['passed']} for g in d['gates']],steps=rows)

out={}
for name in ['wedge','mixed','mixed2']:
    data=np.load(root/f'references/claude-{name}.npz'); cols=(len(data['angles_deg'])//180)
    ref={p:data[f'ref_{p}'][::cols] for p in ('TE','TM')}; zz=np.load(root/f'traced/{name}-L0/fields.npz'); assert np.array_equal(zz['azimuth'],data['angles_deg'][::cols]); baseline=rays(zz,0)
    for L in [0,4,8]:
       key=f'{name}-L{L}';out[key]=steps(root/f'traced/{key}',ref,baseline)
    for state in ['initial','accepted']:
       for mode in ['frozen','first','all']:
           key=f'{name}-{state}-{mode}'; pa=root/f'interventions/{key}'
           if (pa/'run.json').exists():out[key]=steps(pa,ref)
data=np.load(root/'references/claude-small.npz');ref={p:data['ref_'+p][::len(data['angles_deg'])//180] for p in ('TE','TM')}
for name in ['small-mixed-L0','small-mixed-L12']:
 pa=root/f'traced/{name}'
 if (pa/'run.json').exists():out[name]=steps(pa,ref)
source=root/'references/own-n84-g6-p3/fields.npz'
if source.exists():
    truth=np.load(source);ref={'TE':truth['0_VV'],'TM':truth['0_HH']}
    for pa in list((root/'own-runs').glob('*'))+list((root/'references').glob('own-*')):
        if (pa/'run.json').exists():out[pa.name]=steps(pa,ref)
print(json.dumps(out,indent=1))
