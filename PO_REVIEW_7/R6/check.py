"""Check the submitted test outcomes, all independent criteria and complex-field comparisons."""
from pathlib import Path
import gzip,hashlib,json
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
def read(name):
    return pd.read_csv(HERE/(name+'.csv'),float_precision='round_trip')
patch=gzip.decompress((HERE/'candidate.patch.gz').read_bytes())
assert hashlib.sha256(patch).hexdigest()=='b2ac03ad7156b608e97cfe1713010929b6611eb1efb430713568140115efe082'
assert patch.count(b'+++ b/GRIM_Backend/po/calculation/')==3
data=json.loads((HERE/'pool.json').read_text())
assert data['after_joints']==data['after_first']
assert data['after_joints']['children']==data['after_first']['ghost']
assert data['after_close']['children']==data['final']['children']==[]
assert not data['second']['failed'] and data['second']['count']==5
assert len(data['first']['failed'])==(5 if data['after_joints']['children'] else 0)
failed={'Geometry.test_edge','Transfer.test_transfer','Transform.test_diagonals','Transform.test_turn'}
results=[]
for mode,count in [('base',6),('trial',3)]:
    folder=HERE/mode
    sub=read(mode+'/submission')
    isolated=read(mode+'/isolated')
    assert len(isolated)==5 and (isolated.outcome=='pass').all()
    assert len(sub)==sub.test.nunique()==173
    assert set(sub[sub.outcome!='pass'].test) in [set(),set(isolated.test)]
    if mode=='trial':assert list(base_tests)==list(sub.test)
    else:base_tests=sub.test
    known=failed if mode=='trial' else failed|{'Metal.test_mixed','Transform.test_mirror'}
    obs=json.loads((folder/'observations.json').read_text())
    assert len(obs['status'])==15 and {k for k,v in obs['status'].items() if v!='PASS'}==known
    levels=read(mode+'/levels')
    assert len(levels)==238
    err=levels.test_dBsm-levels.base_dBsm
    np.testing.assert_allclose(err,levels.difference_dB,atol=1e-10)
    assert (abs(err)>3).sum()==count
    for k,v in levels.groupby('test'):
        s=obs['details'][k]
        assert s['samples']==len(v) and s['over3']==(v.difference_dB.abs()>3).sum()
    bydepth=read(mode+'/depth')
    assert bydepth.samples.sum()==238 and bydepth.over3.sum()==count
    results.append(levels)
a,b=results
assert a.iloc[:,:6].equals(b.iloc[:,:6])
assert ((a.difference_dB.abs()<=3)&(b.difference_dB.abs()>3)).sum()==0
d=read('interaction')
assert len(d)==4080 and read('interaction_depth').n.sum()==4080
for i,path in enumerate(['R1/saved','R2/extra_raw','R3/sweep_local'],1):
    with np.load(HERE/f'trial/smoke{i}.npz') as test, np.load(HERE.parent/(path+'.npz')) as ref:
        for k in test:
            if k in ['cpu_s','wall_s','peak_MiB']:continue
            x=ref[k]
            y=test[k]
            z=d[(d.study==i)&(d.case==k)]
            db=lambda a:10*np.log10(4*np.pi*abs(a)**2)
            for left,right in [(x,y),(z.isolated_dBsm,db(x)),(z.together_dBsm,db(y)),
                    (z.depth_dB,db(x).max(0)-db(x)),(z.abs_delta_m,abs(y-x)),
                    (z.difference_dB,db(y)-db(x))]:
                np.testing.assert_allclose(np.ravel(left),np.ravel(right),atol=1e-10,rtol=1e-10)
print('R6 checked the patch, both 173-test runs, child ownership, 15 review criteria and 4,080 interaction levels.')
