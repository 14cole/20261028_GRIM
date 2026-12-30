"""Verify geometry identity, thresholds, path lengths and common controls."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from records import PREV,load,db,old,new
def eq(a,b):np.testing.assert_allclose(a,b,rtol=1e-9,atol=1e-9)
def csv(k):return pd.read_csv(HERE/(k+'.csv'))
with np.load(HERE/'mesh.npz') as g,np.load(HERE.parent/'surfaces.npz') as surf:
    t=g['triangles']
    u,v=surf['s3_std'],surf['s3_reverse']
    z=t[:,:,2]
    changed=(~g['fin'])&((z.max(1)<.05080001)|(z.min(1)>.20319999))
    assert changed.sum()==1152
    assert np.array_equal(np.any(t!=u,axis=(1,2)),changed)
    assert np.array_equal(t[changed],v[changed])
    a=u[changed].reshape(-1,6,3)
    assert np.linalg.svd(a-a.mean(axis=1,keepdims=True),compute_uv=False)[:,-1].max()<1e-12
    def area(u):
        return np.linalg.norm(np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0]),axis=1).sum()/2
    assert abs(area(t)-area(u))<1e-12
    with np.load(HERE/'fields_6_10_16_s3_strip.npz') as f:
        assert f['mode'].tolist()==[32,40]
        assert f['triangles']==7632 and f['rows']==11544 and f['meridian']==733
        assert f['residual'].max()<1e-9 and f['audit'][:,-1].max()<1e-9
        assert f['sym'].max()<1e-9 and f['body_cond'].max()<1e9
        eq(g['xyz'],f['root_xyz'])
        eq(f['root_xyz'],load('s3_std')['root_xyz'])
        x,y=f['amp']
d=csv('levels')
before=pd.read_csv(HERE.parent/'levels.csv')
a=load('s3_std')['amp'][-1]
b=load('s3_reverse')['amp'][-1]
assert len(d)==432
eq(before.ref_dBsm,d.ref_dBsm)
eq(before.depth_dB,d.depth_dB)
older=[db(load(k)['amp'][-1]) for k in old]+[db(load('s1_std')['amp'][0])]
recent=[db(load(k)['amp'][i]) for k in new for i in [0,1]]+[db(x),db(y)]
eq(d.fresh_range_dB,np.ptp(recent,axis=0).ravel())
eq(d.range_dB,np.ptp(recent+older,axis=0).ravel())
for k,r in [('original',a),('strip',y),('lower',x),('reverse',b),('two',load('s2_std')['amp'][-1])]:
    eq(d[k+'_dBsm'],db(r).ravel())
    eq(d[k+'_dB'],db(r).ravel()-d.ref_dBsm)
for k in ['po','option']:eq(before[k+'_dB'],d[k+'_dB'])
for row in csv('paths').itertuples():
    sel=((d.el_deg==0) if row.cut=='broadside' else (d.el_deg!=0))
    if row.pol!='both':sel&=(d.pol==row.pol)
    p=d[sel]
    assert (row.n,row.strip_over3,row.all_over3,row.rest_over3)==(len(p),(abs(p.strip_dB)>3).sum(),
        (abs(p.reverse_dB)>3).sum(),(abs(p.strip_dB-p.reverse_dB)>3).sum())
    eq(row.relative,np.linalg.norm((y-a).ravel()[sel])/np.linalg.norm((b-a).ravel()[sel]))
for row in csv('bands').itertuples():
    mask=d.depth_from_dB==row.depth_from_dB
    if row.scope=='screened':mask&=d.screened
    assert (mask.sum(),(abs(d.loc[mask,row.method+'_dB'])>3).sum())==(row.n,row.over3)
assert len(list(HERE.glob('*.png')))==2
print('R2 strip follow-up verified 1,152 changed triangles, 19 controls, signed path checks and depth groups.')
