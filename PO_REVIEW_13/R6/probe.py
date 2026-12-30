"""Trace direct surface and bounce fields in the tab and exercise quarter-turn symmetry."""
from pathlib import Path
import time,sys,resource
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R7'))
import po
g=po.g
tab=po.tab
m=tab.m
from ghost_backend.assembly.fields import radar_frame_basis

def rotate(t):
    return t[..., [1,0,2]]*np.array([-1,1,1])

def mesh():
    g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
    g.TIP_MM=4/po.long.factor
    tri=g.exterior('full',3)
    n=np.count_nonzero(~g._fins)
    # The generating routines store four wall sectors followed by four arms.
    assert not g._fins[:n].any() and g._fins[n:].all()
    p=np.r_[np.roll(np.arange(n),-n//4),np.roll(np.arange(n,len(tri)),-(len(tri)-n)//4)]
    assert np.array_equal(p[p[p[p]]],np.arange(len(p)))
    target=rotate(tri)
    diff=abs(tri[p]-target)
    assert diff.max()<1.e-12
    print('quarter-turn triangles',len(tri),n,'worst coordinate dx',diff.max(),'m',flush=True)
    return tri,p,n

def exact(tri,n):
    # Round every coordinate the same way, including shared vertices.
    snap=np.round(tri,12)
    assert len(np.unique(snap.reshape(-1,3),axis=0))==len(np.unique(tri.reshape(-1,3),axis=0))
    return snap

def run(label,tri,el=g.EL,freq=(3.,5.,10.),az=g.AZ):
    surf=[];bounce=[];raw=[];stats={}
    phase=m._phase_sums
    multi=m._Bounces.field
    fields=m.MeshBody.fields
    def surface(r,k,w,c,*more):
        if more:return phase(r,k,w,c,*more)
        z=phase(r,k,w,c)
        surf.append(-.5j/np.pi*k*z)
        return z
    def more(self,*args,**kw):
        z=multi(self,*args,**kw)
        bounce.append(z[0].copy())
        return z
    def capture(self,*a,**kw):
        z=fields(self,*a,**kw)
        raw.append(z.copy())
        stats.update(grouped=self._cells is not None,n_free=self.shape.free.sum(),
                     n_corners=len(self._corners),n_traced=len(self._traced),
                     n_groups=len(np.unique(self._group)),n_bounces=len(self._bounces.corners),
                     longest=self._longest)
        return z
    with tab.tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'B.stl'
        tab.stl(src,tri)
        w,c=time.perf_counter(),time.process_time()
        with patch.object(m.MeshBody,'fields',capture),patch.object(m._Bounces,'field',more),patch.object(m,'_phase_sums',surface):
            meta=m.estimate_body_from_mesh(src,units='meters',output_grim=src.with_suffix('.grim'),
                    round_body=False,frequencies_ghz=list(freq),azimuths_deg=az,elevations_deg=el)
        with np.load(meta['output']) as q:amp=q['rcs_complex'][...,:2]
        stats.update(cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w,
                     peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    u,b=radar_frame_basis(az,el,m.NOSE_AZIMUTH_DEG)
    assert len(surf)==len(bounce)==len(u) and len(raw)==1
    def radar(H):
        return np.einsum('nai,nfab,nbi->nfi',b,H,b).reshape(amp.shape)
    a=radar(raw[0][:,:,[0,2,2,1]].reshape(len(u),len(freq),2,2))
    np.testing.assert_allclose(a,amp,rtol=0,atol=2.e-12)
    direct=radar(np.array(surf)[:,:,None,None]*np.eye(2))
    vx=np.array(bounce)
    extra=radar((vx+vx.swapaxes(-2,-1))/2)
    edge=amp-extra-direct
    res=dict(amp=amp,surface=direct,edge=edge,bounce=extra,one=amp-extra,
          GHz=freq,az=az,el=el,warnings=str(meta['warnings']),**stats)
    np.savez_compressed(HERE/(label+'.npz'),**res)
    print(label,stats,flush=True)
    for key in ['amp','one','surface','edge','bounce']:
        h=res[key];d=np.roll(h,-len(az)//4,axis=0)
        print(key,'max mm',abs(d-h).max()*1.e3,'max dB',abs(20*np.log10(abs(d/h))).max(),flush=True)

if __name__=='__main__':
    t,p,n=mesh()
    for label in sys.argv[1:]:
        if label=='native':run(label,t)
        elif label=='snap':
            z=exact(t,n)
            np.testing.assert_array_equal(z[p],rotate(z))
            run(label,z)
        elif label=='reverse':run(label,t[::-1])
        else:raise ValueError(label)
