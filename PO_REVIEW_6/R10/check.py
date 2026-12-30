"""Recompute signed totals, depth counts and diagnostic cuts from losslessly stored fields."""
from fields import HERE,read
import numpy as np
import pandas as pd

def db(a):
    return 10*np.log10(np.maximum(4*np.pi*abs(a)**2,1e-100))
def equal(a,b):
    np.testing.assert_allclose(np.ravel(a),np.ravel(b),atol=1e-8,rtol=0)
def table(name):return pd.read_csv(HERE/(name+'.csv'))
s=table('summary')
c=table('costs')
m=table('misses')
sh=table('shifts')
t=table('azimuth')
d=table('depth')
assert len(s)==36 and len(c)==4 and len(t)==(360+12)*6*3
for suite,n in [('fins',432000),('vehicles',1440)]:
    a=s[s.suite==suite]
    assert len(a)==18 and a.samples.sum()==3*n
    assert a.over3.sum()==(m.suite==suite).sum()
    assert a.over1e6th.sum()==(sh.suite==suite).sum()
    for method in ['original','native']:
        x=table(suite+'_'+method)
        z=c[(c.suite==suite)&(c.method==method)].iloc[0]
        assert len(x)==6 and z.looks==n and (x.cpu_s>0).all()
        equal(x.cumulative_cpu_s.max(),z.cpu_min*60)
        equal(x.cumulative_wall_s.max(),z.elapsed_min*60)
    for key,az,el,f,ref,trial in read(suite):
        assert ref.shape==trial.shape==(len(az),len(el),len(f),3)
        assert np.isfinite(ref).all() and np.isfinite(trial).all()
        shape,coat=key.split('_')
        for j,p in enumerate(['VV','HH','VH']):
            def subset(z):return z[(z.suite==suite)&(z['shape']==shape)&(z.coating==coat)&(z.pol==p)]
            z=subset(a).iloc[0]
            q=subset(t)
            x=db(ref[...,j])
            err=db(trial[...,j])-x
            i,u,v=np.unravel_index(abs(err).argmax(),err.shape)
            equal(z.max_abs_dB,abs(err[i,u,v]))
            equal(z.max_m,abs(trial[...,j]-ref[...,j]).max())
            equal(q.delta_dB,err[:,u,v])
            equal(q.original_dBsm,x[:,u,v])
            equal(q.depth_dB,x[:,u,v].max()-x[:,u,v])
            assert z.over3==(abs(err)>3).sum()==len(subset(m))
            assert z.over1e6th==(abs(err)>1.e-6).sum()==len(subset(sh))
            assert z.unequal==(ref[...,j]!=trial[...,j]).sum()
            assert z.samples==subset(d).samples.sum() and z.over3==subset(d).over3.sum()
print('Compared all 1,296,000 fin and 4,320 whole-vehicle complex samples, including weak results.')
