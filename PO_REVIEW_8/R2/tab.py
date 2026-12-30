"""Get the submitted full-size PO, its bare estimate and GHOST fields in a single pass."""
from pathlib import Path
import sys,resource,time
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R7'))
import po
from GRIM_Backend.po.calculation import round_body as rb
m=po.tab.m
angles=po.g.AZ
el=po.g.EL

def run():
    po.long.HERE=HERE
    results={}
    raw=[]
    timing=[]
    def wrap(fn):
        def observe(*a,**kw):
            before=time.process_time()
            y=fn(*a,**kw)
            timing.append(time.process_time()-before)
            raw.append(y.copy())
            return y
        return observe
    with patch.object(m.MeshBody,'fields',wrap(m.MeshBody.fields)),patch.object(rb,'solved_fields',wrap(rb.solved_fields)):
        po.run(3,'option')
    from ghost_backend.assembly.fields import radar_frame_basis
    u,b=radar_frame_basis(angles,el,m.NOSE_AZIMUTH_DEG)
    assert len(raw)==3
    for name,q in zip(['po','alone','ghost'],raw):
        H=q[:,:,[0,2,2,1]].reshape(len(u),3,2,2)
        results[name]=np.einsum('nai,nfab,nbi->nfi',b,H,b).reshape(len(angles),len(el),3,2)
    with np.load(HERE/'option_3.npz') as f:
        np.testing.assert_allclose(results['po']-results['alone']+results['ghost'],f['amp'],rtol=0,atol=2e-12)
    np.savez_compressed(HERE/'parts.npz',**results,seconds=timing)
    po.run(3,'po')
    np.testing.assert_allclose(np.load(HERE/'po_3.npz')['amp'],results['po'],atol=2e-12,rtol=0)
if __name__=='__main__':run()
