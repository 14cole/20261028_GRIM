"""Run both tab choices independently at 10 GHz and trace the option's complex parts."""
import sys,os,time,resource
from pathlib import Path
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R7'))
import po
from GRIM_Backend.po.calculation import round_body as rb
from ghost_backend.assembly.fields import radar_frame_basis

def run(method):
    assert method in ('po','option')
    g=po.g
    g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
    g.TIP_MM=4/po.long.factor
    tri=g.exterior('full',3)
    assert len(tri)==15072
    np.testing.assert_allclose(np.ptp(tri[:,:,2]),2.4384,rtol=0,atol=1.e-10)
    assert np.all(np.linalg.norm(tri[~g._fins,:,:2],axis=-1)<=.1016+1.e-10)
    tab=po.tab
    m=tab.m
    raw=[]
    def trace(fn):
        def call(*a,**kw):
            value=fn(*a,**kw)
            raw.append(value.copy())
            return value
        return call
    with tab.tempfile.TemporaryDirectory() as work:
        src=Path(work)/'drawingB.stl'
        tab.stl(src,tri)
        w,c=time.perf_counter(),time.process_time()
        with patch.object(m.MeshBody,'fields',trace(m.MeshBody.fields)),patch.object(rb,'solved_fields',trace(rb.solved_fields)):
            meta=m.estimate_body_from_mesh(src,units='meters',output_grim=src.with_suffix('.grim'),
                round_body=method=='option',frequencies_ghz=[10.],azimuths_deg=g.AZ,elevations_deg=g.EL)
        with np.load(meta['output']) as q:amp=q['rcs_complex'][:,:,0,:2]
        out=dict(amp=amp,GHz=10,az=g.AZ,el=g.EL,triangles=len(tri),cpu_s=time.process_time()-c,
             wall_s=time.perf_counter()-w,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
             warnings=str(meta['warnings']))
    assert np.isfinite(amp).all() and amp.shape==(72,3,2)
    assert len(raw)==(3 if method=='option' else 1)
    u,b=radar_frame_basis(g.AZ,g.EL,m.NOSE_AZIMUTH_DEG)
    for key,q in zip(['po','alone','ghost'],raw):
        H=q[:,:,[0,2,2,1]].reshape(len(u),1,2,2)
        out[key]=np.einsum('nai,nfab,nbi->nfi',b,H,b).reshape(len(g.AZ),len(g.EL),2)
    target=out['po']
    if method=='option':target=target-out['alone']+out['ghost']
    np.testing.assert_allclose(target,out['amp'],atol=2.e-12,rtol=0)
    print(method,out['triangles'],out['cpu_s'],out['peak_MiB'],meta['warnings'],flush=True)
    np.savez_compressed(HERE/(method+'.npz'),**out)

if __name__=='__main__':run(sys.argv[1])
