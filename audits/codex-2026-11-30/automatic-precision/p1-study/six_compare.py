"""Apply GHOST's full six-limit comparator to each polynomial-enrichment comparison."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('checkout',type=Path);args=parser.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
from ghost_backend.runs.quality import evaluate_mesh_convergence

root=Path(__file__).resolve().parent
def bundle(field,freq):
    return {'samples':[dict(frequency_ghz=freq,theta_inc_deg=2*i,theta_scat_deg=2*i,rcs_amp_real=z.real,rcs_amp_imag=z.imag,rcs_linear=float(abs(z)**2)) for i,z in enumerate(field)]}
out={}
for path in (root/'results').glob('*/confirm_p2.npz'):
    d=path.parent;raw=json.loads((d/'record.json').read_text());t=raw['policy']['complex_max_limit']; freq=raw.get('frequency_ghz',4.2 if raw['shape']=='kite' else 2.5)
    kw=dict(complex_max_limit=t,complex_rms_limit=t/2,rms_limit_db=20*t,max_abs_limit_db=100*t,phase_rms_limit_deg=200*t,phase_max_limit_deg=1000*t)
    rs={}
    for name,pair in [('base-fine',('phase0','phase1')),('P1-P2',('published','confirm_p2')),('P2-P3',('confirm_p2','confirm_p3'))]:
        if not (d/(pair[1]+'.npz')).is_file():continue
        with np.load(d/(pair[0]+'.npz')) as a, np.load(d/(pair[1]+'.npz')) as b:
            rs[name]={}
            for p in ('TE','TM'):
                gate=evaluate_mesh_convergence(bundle(a[p],freq),bundle(b[p],freq),**kw)
                rs[name][p]={k:gate[k] for k in ['passed','rms_db','max_abs_db','complex_rms_normalized','complex_max_normalized','phase_rms_deg','phase_max_deg','reason']}
            if name=='base-fine':
                assert all(np.isclose(rs[name][p]['complex_max_normalized'],raw['gates'][i]['complex_max_normalized'],rtol=1e-10,atol=1e-13) for i,p in enumerate(('TE','TM')))
    out[d.name]=rs
(root/'enrichment_gates.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
for name in ['fs-1.5-n2','fs-3.5-n6','kite-n33-0.0001-main-six']:
 for cmp,channels in out.get(name,{}).items():print(name,cmp,[(p,x['passed'],x['reason']) for p,x in channels.items()])
