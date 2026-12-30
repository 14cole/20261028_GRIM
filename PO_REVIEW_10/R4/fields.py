"""Read only frequency-, orientation- and grid-matched triangular and whole-surface fields."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NINE=ROOT/'PO_REVIEW_9'
sys.path.insert(0,str(NINE))
from assess import candidates,db,read,c,frame

def controls(shape,f):
    code='full' if shape=='A' else 'swept'
    base=NINE/('R1' if shape=='A' else 'R4')
    presets=['d','c','b','e','q','z'] if f==3 else ['d','c','fine','az']
    stack=[]
    for tag in presets:
        loc=base/'refined' if tag in ('fine','az') else base
        with np.load(loc/f'{code}_{f}_{tag}.npz') as z:
            assert z['GHz']==f and str(z['case'])==code
            assert z['diag'][:,1].max()<1e-7 and z['symmetry'].max()<1e-7
            np.testing.assert_array_equal(z['az'],c.AZ)
            np.testing.assert_array_equal(z['el'],c.EL)
            a,b=z['amp'],z['bare']
            np.testing.assert_allclose(a-b,np.tile(z['sector'].sum(0).reshape(18,3,2),(4,1,1)),atol=1e-12)
            stack.append([a,b])
    with np.load(NINE/'R3'/f'ghost_{f}.npz') as g:
        assert np.all(g['converged'])
        smooth=g['amp'][-1]
    return presets,*np.stack(stack).swapaxes(0,1),smooth

def pair(shape,f,name):
    code='full' if shape=='A' else 'swept'
    whole=dict(candidates(code,f))[name]
    if name=='reduced':n,p,m=4,8,16
    elif name=='coupled':n,p,m=5,12,24
    else:raise ValueError(name)
    if shape=='A':
        folder=NINE/'R3'
        tag='trial' if n==4 else 'std'
    else:
        folder=NINE/'R3' if (n,f)==(4,5) else HERE
        tag='swept'
    bare=folder/f'fields_{n}_{f}_{p}_{tag}.npz'
    times=[]
    with np.load(whole) as a,np.load(bare) as b:
        for key in ['seams','ends','meridian','mode']:
            np.testing.assert_array_equal(a[key],b[key])
        np.testing.assert_allclose(a['body_cond'],b['body_cond'],rtol=1e-7)
        assert a['mode'][-1]==m and b['triangles']==(1792 if n==4 else 2720)
        assert b['root_xyz'].size==0 and a['root_xyz'].size>0
        phi=np.angle(a['root_xyz'][:,:,0]+1j*a['root_xyz'][:,:,1],deg=True)
        offset=(phi-(12 if shape=='A' else 19)+45)%90-45
        np.testing.assert_allclose(abs(offset).max(),1.875,atol=1.e-7)
        assert a['amp'].shape==b['amp'].shape==(2,72,3,2)
        for label,path,z in [('whole',whole,a),('bare',bare,b)]:
            assert z['residual'].max()<1e-9 and z['sym'].max()<1e-9 and z['audit'][:,-1].max()<1e-9
            values={k:z[k].ravel()[-1] for k in ('cpu_s','wall_s','peak_MiB','triangles','rows',
                'meridian','mode','residual','body_cond')}
            times.append(dict(shape=shape,GHz=f,grid=name,field=label,path=str(path.relative_to(ROOT)),**values))
        return a['amp'][-1],b['amp'][-1],times

def terms(T,H,R,B):
    # Actual fields in meters. The increment includes the entire redistribution.
    total=T-R
    skin=H-B
    fins=(T-H)-(R-B)
    np.testing.assert_allclose(total,skin+fins,rtol=1e-8,atol=3e-15)
    return total,skin,fins
