"""A clipped receive sector, per-channel normalization and coherent cancellation."""
import json,sys
from unittest.mock import patch
import numpy as np
import model,guard
import spectrum as sp
from score import write
from ghost_backend.twod.assembly import kernels as K
def run(name):
    z=json.load(open('raw/'+name+'-points.json'))['roots'][0]
    windows=[10.,.01,.00001,1.e-8]
    grids=[z['obs']+np.linspace(-w,w,321) for w in windows]+[np.arange(360.)]
    components=[];base=K.farfield
    def capture(mesh,density,k,ang,potential,order=8,element_mask=None,projection='matched',prepared_projection=None):
        record=[]
        for i,a in enumerate(grids):
            plan=K.GridProjection(mesh,k,a)
            args=(mesh,density,k,a,potential,order,element_mask,'grid',plan)
            fields=np.array([fn(*args) for fn in (base,sp.spectral,guard.guarded)])
            assert np.array_equal(fields[2],fields[0 if i<len(windows) else 1])
            record.append(fields)
        components.append(record)
        return record[-1][0].copy()
    with patch.object(K,'farfield',capture):
        a,r=model.run(name,'dense',[z['inc']],grids[-1])
    assert len(components)==4
    p=z['pol'];peak=abs(a[0,:,p]).max()
    out=[]
    for j,w in enumerate(windows+[180.]):
        b,t,g=components[2*p][j]+components[2*p+1][j]
        sub=abs(b).max()
        if j==len(windows): assert np.array_equal(b[0],a[0,:,p])
        out.append(dict(case=name,polarization='VV' if not p else 'HH',half_width_deg=w,sector_peak_over_full=sub/peak,
          bare_over_sector=abs(t-b).max()/sub,bare_over_full=abs(t-b).max()/peak,guard_over_sector=abs(g-b).max()/sub))
    return out
if __name__=='__main__':
    rows=run('metal')+run('magnet')
    write('sector',rows)
