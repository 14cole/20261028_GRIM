"""Evaluate extra refinements offline without editing or calling the frozen selector."""
import json,sys
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parent/'nystrom'))
from coated import solve
for case,refname in [('vacuum_core','ghost_core_evacuum_r1_s96_p2'),('dielectric_core','ghost_core_elossless_r1_s48_p2')]:
    cfg=json.loads((p/'other'/(case+'.json')).read_text())
    pols=('TE','TM')
    rec=json.loads((p/'negative'/(case+'_1e-3')/'record.json').read_text())
    layers=rec['levels'];prev=np.load(p/'negative'/(case+'_1e-3')/'fields.npz')
    last={k:prev[f'{len(layers)-1}_{k}'] for k in pols}
    ref=np.load(p.parent/'resonance'/'results'/(refname+'.npz'))
    hist={float(t):[] for t in (1e-3,1e-4)}
    for t in hist:
        b=0
        for lev in layers:
            c=lev['change']
            b=b+1 if c and max(c.values())<=t/2 else 0
        hist[t]=[b]
    out=[];fields={}
    for depth in (10,11,12):
        r=solve(np.array(cfg['outer_ccw']),np.array(cfg['core_ccw']),cfg['frequency_ghz'],
                complex(*cfg['eps_r']),complex(*cfg['mu_r']),np.array(cfg['angles_deg']),order=6,depth=depth,
                near_order=24,batch_size=128,heldout=False)
        now=r['fields']
        changes={k:float(np.max(abs(now[k]-last[k]))/np.max(abs(now[k]))) for k in pols}
        errors={k:float(np.max(abs(now[k]-ref[k]))/np.max(abs(ref[k]))) for k in pols}
        for t in hist:
            hist[t].append(hist[t][-1]+1 if max(changes.values())<=t/2 else 0)
        out.append(dict(depth=depth,changes=changes,reference_error=errors,diagnostics=r['diagnostics'],
                        hypothetical_streak={k:v[-1] for k,v in hist.items()}))
        for k in pols:fields[f'd{depth}_{k}']=now[k]
        last=now
        print(case,depth,changes,errors,hist,flush=True)
    target=p/'negative_tail';target.mkdir(exist_ok=True)
    (target/(case+'.json')).write_text(json.dumps(out,indent=2)+'\n')
    np.savez_compressed(target/(case+'.npz'),angles_deg=np.array(cfg['angles_deg']),**fields)
