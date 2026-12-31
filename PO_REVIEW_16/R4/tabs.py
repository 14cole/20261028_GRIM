"""Run unmodified PO options and capture the round profile and complex fields."""
import sys,time,resource
from pathlib import Path
from unittest.mock import patch
import numpy as np
from candidate import half_taper,widen_disk,HERE,ROOT

sys.path.insert(0,str(ROOT/'PO_REVIEW_6/R7'))
import po
from GRIM_Backend.po.calculation import round_body as rb
from ghost_backend.assembly.fields import radar_frame_basis

def run(drawing,method):
    assert method in ('po','option','uniform')
    half_taper(po.long,drawing)
    if method=="uniform":widen_disk(po.long)
    g=po.g
    tri=g.exterior('full',3)
    assert len(tri)=={'A':14752,'B':15072}[drawing]
    np.testing.assert_allclose(np.ptp(tri[:,:,2]),2.4384,rtol=0,atol=1.e-10)
    x=tri[g._fins].reshape(-1,3)
    z=x[abs(np.linalg.norm(x[:,:2],axis=1)-po.long.radius(x[:,2]))<1.e-10,2]
    np.testing.assert_allclose([z.min(),z.max()],[.0508,.2032],rtol=0,atol=1.e-10)
    xyz=tri[~g._fins].reshape(-1,3)
    tube=xyz[(xyz[:,2]<=1.8288)&(xyz[:,2]>1.e-10)]
    np.testing.assert_allclose(np.linalg.norm(tube[:,:2],axis=-1),po.long.radius(tube[:,2]),
                               atol=1.e-10,rtol=0)
    tab=po.tab
    m=tab.m
    raw=[]
    profile={}
    def trace(fn):
        def call(*a,**kw):
            if fn.__name__=='solved_fields':
                body=a[0] if a else kw['body']
                for k in ('axis','foot','outline','shown','sides'):
                    profile[k]=getattr(body,k)
            value=fn(*a,**kw)
            raw.append(value.copy())
            return value
        return call
    with tab.tempfile.TemporaryDirectory() as work:
        src=Path(work)/f'{drawing}.stl'
        tab.stl(src,tri)
        w,c=time.perf_counter(),time.process_time()
        with patch.object(m.MeshBody,'fields',trace(m.MeshBody.fields)),patch.object(rb,'solved_fields',trace(rb.solved_fields)):
            meta=m.estimate_body_from_mesh(src,units='meters',output_grim=src.with_suffix('.grim'),
                round_body=method=='option',frequencies_ghz=[10.],azimuths_deg=g.AZ,elevations_deg=g.EL)
        with np.load(meta['output']) as q:amp=q['rcs_complex'][:,:,0,:2]
        out=dict(amp=amp,GHz=10,az=g.AZ,el=g.EL,triangles=len(tri),cpu_s=time.process_time()-c,
             wall_s=time.perf_counter()-w,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
             warnings=str(meta['warnings']),**profile)
    assert np.isfinite(amp).all() and amp.shape==(72,3,2)
    assert len(raw)==(3 if method=='option' else 1)
    u,b=radar_frame_basis(g.AZ,g.EL,m.NOSE_AZIMUTH_DEG)
    for key,q in zip(['po','alone','ghost'],raw):
        H=q[:,:,[0,2,2,1]].reshape(len(u),1,2,2)
        out[key]=np.einsum('nai,nfab,nbi->nfi',b,H,b).reshape(len(g.AZ),len(g.EL),2)
    target=out['po']
    if method=='option':target=target-out['alone']+out['ghost']
    np.testing.assert_allclose(target,out['amp'],atol=2.e-12,rtol=0)
    print(drawing,method,out['triangles'],out['cpu_s'],out['peak_MiB'],meta['warnings'],flush=True)
    np.savez_compressed(HERE/f'{drawing}_{method}.npz',**out)

if __name__=='__main__':run(*sys.argv[1:])
