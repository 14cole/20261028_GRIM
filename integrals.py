"""Independent tensor integration with u=t^4 and SciPy Hankel functions."""
from pathlib import Path
import trial,radial,smoke
import json
import numpy as np
from scipy.special import hankel2
from numpy.polynomial.legendre import leggauss
from concurrent.futures import ThreadPoolExecutor

def reference(bits,geo,obs,k,n=48,m=20):
    z,w=leggauss(n)
    z,w=.5*z+.5,w*.5
    zz,ww=leggauss(m)
    t,v=np.meshgrid(z,.5*zz+.5,indexing='ij')
    u=t**4
    wt=(w[:,None]*ww[None,:]*.5*4*t**3*u).ravel()
    (a,b,c,d,h,g,no)=geo
    dx=(b-a)*(1 if bits[0] else -1)
    dy=(d-c)*(1 if bits[1] else -1)
    total=np.zeros((2,2,2),complex)
    for x,y in [(u,u*v),(u*v,u)]:
        x=x.ravel()
        y=y.ravel()
        disp=dx[:,None]*x-dy[:,None]*y
        r=np.hypot(*disp)
        p=x if bits[0] else 1.-x
        q=y if bits[1] else 1.-y
        s= .25j*hankel2(0,k*r)
        dk= .25j*k*hankel2(1,k*r)*(no@disp)/r*(-1 if obs else 1)
        for j,G in enumerate([s,dk]):
            total[j]+=h*g*(np.array([1-p,p])*(G*wt))@np.array([1-q,q]).T
    return total

def run():
    err=np.zeros(2)
    referr=np.zeros(2)
    resolved=np.zeros(2)
    legacy=np.zeros(2)
    refined=np.zeros(2)
    cases=0
    side=0
    for bits,geo,obs in smoke.scene(360):
        for k in (1.,21.,19-10j,72.-2.4j):
            expected=radial.base(None,bits,k,obs,9,geometry=geo)
            actual=radial.batch(None,bits,k,obs,9,geometry=geo)
            err=np.maximum(err,[np.max(np.max(abs(x-y),axis=(1,2))/np.maximum(1.e-20,np.max(abs(x),axis=(1,2)))) for x,y in zip(expected,actual)])
            cases+=len(bits)
        # Check both outputs, disabled layer, and edge of each expansion interval.
        for i in range(40):
            a,b,c,d,h,g,no=(z[i] for z in geo)
            dx=(b-a)*(1 if bits[i,0] else -1)
            dy=(d-c)*(1 if bits[i,1] else -1)
            if radial.op._touching_is_acute(dx[None,:],dy[None,:])[0]:continue
            scale=[1.e-3,1.,1.e3][i%3]
            item=[v*scale for v in (a,b,c,d,h,g)]+[no]
            block=tuple(np.asarray(z)[None,...] for z in item)
            target=[.12499999,.12500001,.49999999,.50000001,1.49999999,1.e-5][i%6]
            k=target/(scale*(h+g))*np.exp(-1j*(i%5)*.3)
            args=(None,bits[i:i+1],k,obs,8)
            before=radial.counter['eligible']
            value=radial.batch(*args,geometry=block)
            assert radial.counter['eligible']==before+1
            truth=reference(bits[i],item,obs,k)
            referr=np.maximum(referr,[abs(v[0]-z).max()/max(abs(z).max(),1.e-25) for v,z in zip(value,truth)])
            high=reference(bits[i],item,obs,k,48,48)
            old=radial.base(*args,geometry=block)
            fine=radial.batch(None,bits[i:i+1],k,obs,40,geometry=block)
            for method,stat in ((value,resolved),(old,legacy),(fine,refined)):
                np.maximum(stat,[abs(v[0]-z).max()/max(abs(z).max(),1.e-25) for v,z in zip(method,high)],out=stat)
            for j in (0,1):
                one=radial.batch(*args,j==0,j==1,geometry=block)
                assert np.allclose(one[j],value[j],rtol=3e-15,atol=0.) and not one[1-j].any()
            side+=1
        # A gap or an out-of-range product always uses the solver rule.
        for x,k in [(2.e-10,1.),(0.,1.e3),(0.,2.+.001j)]:
            sample=tuple(z[:24].copy() for z in geo)
            sample[2][:,0]+=x
            sample[3][:,0]+=x
            before=radial.counter['eligible']
            results=[f(None,bits[:24],k,obs,8,geometry=sample) for f in (radial.base,radial.batch)]
            assert radial.counter['eligible']==before and np.array_equal(*results)
        def kernel(_):
            return radial.batch(None,bits[:32],3-2j,obs,10,geometry=tuple(z[:32] for z in geo))
        control=kernel(None)
        with ThreadPoolExecutor(4) as ex:
            for out in ex.map(kernel,range(20)):assert np.array_equal(out,control)
    print(err,referr,resolved,legacy,refined,flush=True)
    assert np.max(abs(legacy-resolved))<1.e-13 and refined.max()<1.e-12
    assert err.max()<1.e-12 and referr.max()<1.e-12
    return dict(stock_pairs=cases,stock_max_rel=err.tolist(),independent_pairs=side,independent_max_rel=referr.tolist(),
        vs_high=resolved.tolist(),stock_vs_high=legacy.tolist(),order40_vs_high=refined.tolist(),
        isolated_layer_calls=2*side,fallback_pairs=144,concurrent_batches=40)
if __name__=='__main__':
    row=run()
    print(row)
    Path('results/kernel.json').write_text(json.dumps(row,indent=2)+'\n')
