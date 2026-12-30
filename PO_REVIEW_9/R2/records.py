"""Common archive and geometry conventions for R2."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREV=ROOT/'PO_REVIEW_8/R2'
old={'s1_std':'fields_6_10_16_high','s1_reverse':'fields_6_10_16_reverse',
     's1_wall':'diagonals/fields_6_10_16_wall','s1_fins':'diagonals/fields_6_10_16_fins',
     'old_shell':'fields_6_10_12_high','finer_rule':'fields_6_10_16_finer',
     'band5':'fields_5_10_16_high','band7':'fields_7_10_16_high'}
new=['s2_std','s3_std','s2_reverse','s3_reverse']
paths={k:PREV/(s+'.npz') for k,s in old.items()}
paths.update({k:HERE/('fields_6_10_16_'+k+'.npz') for k in new})
def load(label):
    with np.load(paths[label]) as a:return dict(a)
def db(z):
    return 10*np.log10(4*np.pi*abs(z)**2)
def weight(xyz):
    return np.linalg.norm(xyz[:,0]-xyz[:,1],axis=1)**(-.5)
def shifts(a,b,w):
    return w[:,None]*(b['root'][-1]-a['root'][-1]).reshape(len(w),-1)

def descriptor(y,rot):
    # Weighted root flux coefficients. Each column is one incidence and polarization.
    U,s,Vh=np.linalg.svd(y,full_matrices=False)
    pre=np.repeat(np.arange(18)%2==0,6)
    basis=np.linalg.svd(y[:,pre],full_matrices=False)[0][:,0]
    test=y[:,~pre]
    rel=np.linalg.norm(basis.conj()@test)**2/np.linalg.norm(test)**2
    flip=(U[:,0]-U[rot,0]+U[rot[rot],0]-U[rot[rot[rot]],0])/4
    return dict(strength=np.linalg.norm(y),top=s[0]**2/np.sum(s**2),next=s[1]**2/np.sum(s**2),
               quarter_odd=np.linalg.norm(flip)**2,test_top=rel)
def permutation(x):
    v=x.mean(1)
    other=v@np.array([[0.,1,0],[-1,0,0],[0,0,1]])
    err=np.linalg.norm(other[:,None,:]-v[None,:,:],axis=2)
    rot=np.argmin(err,axis=1)
    assert np.max(err.min(axis=1))<1e-10
    assert np.array_equal(rot[rot[rot[rot]]],np.arange(len(v)))
    return rot
def modes(a):
    xyz=a['s1_std']['root_xyz']
    rot=permutation(xyz)
    w=weight(xyz)
    pairs=[('s1_std',k) for k in a if k not in ('s1_std','band5','band7')]
    if 's3_std' in a:
        pairs.extend((k,'s3_std') for k in ('s2_std','s3_reverse') if k in a)
    for i in ('s2','s3'):
        if i+'_reverse' in a:pairs.append((i+'_std',i+'_reverse'))
    rows=[]
    for k,b in a.items():
        if k in ('band5','band7'):continue
        np.testing.assert_array_equal(xyz,b['root_xyz'])
        y=w[:,None]*b['root'][-1].reshape(len(w),-1)
        rows.append(dict(first='none',second=k,**descriptor(y,rot)))
    for i,j in pairs:
        rows.append(dict(first=i,second=j,**descriptor(shifts(a[i],a[j],w),rot)))
    return pd.DataFrame(rows)
