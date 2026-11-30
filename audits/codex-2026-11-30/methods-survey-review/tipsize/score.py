"""Recompute reference spreads, case metrics and pointwise arrays from raw fields."""
import json
from pathlib import Path
import numpy as np
p=Path('results')
def label(path):
    g=path.stem.split('-')
    return (g[1],int(g[2]),int(g[3]))
def rel(v,ref):
    return float(np.max(np.abs(v-ref))/np.max(np.abs(ref)))
data={}
for case in ('tip','long'):
    files=sorted(p.glob(case+'-*.npz'),key=label)
    refs=sorted((x for x in files if label(x)[0]=='ghost'),key=label)
    z=np.load(refs[-1]); last=np.load(refs[-2])
    pols=['TE','TM']
    u={k:rel(last[k],z[k]) for k in pols}
    rows=[]
    fields={}
    for path in files:
        with np.load(path) as a:
            assert np.array_equal(z['angles'],a['angles'])
            meta=json.loads(path.with_suffix('.json').read_text())
            for k in pols:
                fields[path.stem+'__'+k]=a[k]-z[k]
            host=json.loads(path.with_suffix('.host.json').read_text())
            rows.append(dict(id=path.stem,err={k:rel(a[k],z[k]) for k in pols},launch_to_exit=host['launch_to_exit'],peak_MiB=meta['rss_mib'],dofs=meta['dofs']))
    v=np.asarray(meta['corners'])
    left=np.roll(v,1,axis=0)-v; right=np.roll(v,-1,axis=0)-v
    corners=np.rad2deg(np.arccos(np.sum(left*right,axis=1)/(np.linalg.norm(left,axis=1)*np.linalg.norm(right,axis=1))))
    ny=[f for f in files if label(f)[0]=='nystrom']
    checks=[]
    for coarse,fine in zip(ny,ny[1:]):
        with np.load(coarse) as aa,np.load(fine) as bb:
            delta={k:rel(aa[k],bb[k]) for k in pols}
            err={k:rel(bb[k],z[k]) for k in pols}
            checks.append(dict(coarse=coarse.stem,fine=fine.stem,change=delta,ref_error_of_finer=err,error_to_change={k:err[k]/delta[k] for k in pols}))
    data[case]=dict(nystrom_pairs=checks,reference=refs[-1].stem,reference_previous=refs[-2].stem,spread=u,angle_degrees=corners.tolist(),span_wavelength=float(np.ptp(v,axis=0).max()*meta['ghz']*1e9/299792458),rows=rows)
    np.savez_compressed(p/(case+'_differences.npz'), **fields)
Path('summary.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data,indent=1))
