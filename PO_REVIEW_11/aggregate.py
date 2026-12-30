"""Combine only the three finer smooth calculations and common baseline grids."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
P=Path(__file__).resolve().parent
H=P.parent/'PO_REVIEW_9'
def get(path,key='amp'):
    with np.load(path) as z:return z[key]
def db(z):return 10*np.log10(4*np.pi*abs(z)**2)
def combined(f):
    p=12 if f==10 else 10
    c=get(H/'R5/smooth_10_12.npz' if f==10 else P/'R2'/f'smooth_{f:g}_{p}.npz')
    m=np.tile(get(P/'R1/rim12.npz' if f==10 else P/'R5'/f'mag_{f:g}_12.npz'),(72,1,1))
    e=get(P/'R2'/f'efie_{f:g}_{p}.npz')
    values=np.array([c,m,e])
    levels=db(values)
    az,el,pol=np.meshgrid(np.arange(0,360,5),[-60.,0.,60.],['VV','HH'],indexing='ij')
    t=pd.DataFrame(dict(GHz=f,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel()))
    for name,z in zip(['CFIE','MFIE','EFIE'],values):
        t[name+'_dBsm']=db(z).ravel()
        t[name+'_dB']=(db(z)-db(c)).ravel()
        t[name+'_deg']=np.angle(z/c,deg=True).ravel()
    t['range_dB']=np.ptp(levels,axis=0).ravel()
    t['range_deg']=np.ptp(np.angle(values/c,deg=True),axis=0).ravel()
    t['depth_dB']=(db(c).max(1,keepdims=True)-db(c)).ravel()
    t['screened']=t.range_dB<=.5
    for n,L in [(20,330),(32,527),(40,657),(48,789)]:
        src=P/'R3'/f'shell_{n}_{f:g}.npz' if n!=48 else (H/'R5/axial/bare_48.npz' if f==10 else P/'R3/fine'/f'slab_48_{f:g}.npz')
        a=get(src,'bare')
        t[f'B{L}_dBsm']=db(a).ravel()
        t[f'B{L}_dB']=(db(a)-db(c)).ravel()
        t[f'B{L}_deg']=np.angle(a/c,deg=True).ravel()
        t[f'B{L}_worst_dB']=abs(db(a)-levels).max(0).ravel()
    return t
def run(make):
    d=pd.concat([combined(f) for f in [9.95,10,10.05]],ignore_index=True)
    assert len(d)==1296
    assert not d.duplicated(['az_deg','GHz','el_deg','pol']).any()
    d['depth_from']=10*(d.depth_dB//10)
    out=[]
    for key,g in [('all',d),('screened',d[d.screened])]:
        for label,x in [('total',g),*g.groupby('GHz'),*[(f'depth_{n:g}',x) for n,x in g.groupby('depth_from')]]:
            for k in ['B330','B527','B657','B789']:
                out.append(dict(scope=key,group=str(label),method=k,n=len(x),
                    over3=(abs(x[k+'_dB'])>3).sum(),any_over3=(x[k+'_worst_dB']>3).sum(),
                    max_dB=abs(x[k+'_dB']).max(),max_deg=abs(x[k+'_deg']).max()))
    t=pd.DataFrame(out)
    for name,frame in [('channels',d),('aggregate',t)]:
        if make:frame.to_csv(P/(name+'.csv'),index=False)
        pd.testing.assert_frame_equal(pd.read_csv(P/(name+'.csv')),frame,check_dtype=False,atol=1.e-10,rtol=1.e-9)
    print(d.groupby('GHz')[['range_dB','range_deg']].max().round(5))
    print(t[t.group=='total'].round(4).to_string(index=False))
if __name__=='__main__':run('generate' in sys.argv[1:])
