"""Locate a complex monostatic zero by changing frequency and azimuth. Keep all solver return values direct."""
import json,sys,os
import numpy as np
from pathlib import Path
from unittest.mock import patch
import model
from scenes import spec

def mono(case,n,f,theta,method='dense',rhs='off',threads=1):
    def redirect(s,freq,inc,obs,**kwargs):
        return model.b.solve_monostatic_rcs_2d(s,freq,inc,**kwargs)
    with patch.object(model,'solve_bistatic_rcs_2d',redirect),patch.dict(spec,{case:(n,f,spec[case][2])}):
        a,r=model.run(case,method,theta,[0.],rhs=rhs,threads=threads)
    return a[:,0,:],r

def locate(case):
    n,f,p=spec[case];c=n//8;theta=np.arange(0,360,3.)
    fg=f+np.arange(-5,6)*.025
    a=np.stack([mono(case,c,x,theta)[0] for x in fg])
    u=a[:-1,:-1];v=a[1:,:-1];w=a[1:,1:];h=a[:-1,1:]
    wind=sum(np.angle(y*x.conj()) for x,y in [(u,v),(v,w),(w,h),(h,u)])
    choices=[]
    for i,j,pol in zip(*np.where(abs(wind)>np.pi)):
        if j<2 or j>117:continue
        d=(a[i+1,j:j+2,pol]-a[i,j:j+2,pol]).mean()/.025
        b=(a[i:i+2,j+1,pol]-a[i:i+2,j,pol]).mean()/3.
        choices.append((abs((d*b.conjugate()).imag)/(abs(a[i,:,pol]).max()**2),i,j,pol,d))
    if not choices:raise RuntimeError('no crossing')
    _,i,j,pol,d=max(choices)
    x=fg[i]+.0125;y=theta[j]+1.5;hist=[]
    for size in (c,n//2,n):
        for it in range(6):
            delta=.002
            pts=[y,y-delta,y+delta]
            g,r=mono(case,size,x,pts)
            z=g[0,pol];ang=(g[2,pol]-g[1,pol])/(2*delta)
            err=abs(z)/abs(a[i,:,pol]).max()
            hist.append(dict(n=size,f=x,theta=y,relative=float(err),cond=r['cond'],gate=r['gate']))
            print(case,hist[-1],flush=True)
            if err<(1.e-6 if size<n else 1.e-8):break
            if it and abs(dx)>1.e-10:
                est=(z-prev-ang*dy)/dx
                if .3<abs(est/d)<3:d=est
            J=np.array([[d.real,ang.real],[d.imag,ang.imag]])
            dx,dy=np.linalg.solve(J,[-z.real,-z.imag])
            if abs(dx)>.07 or abs(dy)>7:raise RuntimeError('step too large')
            prev=z;x+=dx;y+=dy
    assert hist[-1]['relative']<1e-5
    return dict(f=hist[-1]['f'],theta=hist[-1]['theta'],speed=abs(ang)/abs(a[i,:,pol]).max(),pol=int(pol),history=hist)

def measure(case,trial):
    key=Path('mono')/case
    if trial=='locate':
        val=locate(case)
        with open(str(key)+'-points.json','x') as out:json.dump(val,out,indent=1)
        return
    root=json.load(open(str(key)+'-points.json'))
    delta=np.geomspace(1e-10,.002,32)/root['speed']
    angles=np.unique(np.r_[np.arange(361),root['theta'],root['theta']+delta,root['theta']-delta])
    n=spec[case][0];n=n//4 if trial=='coarse' else n//2 if trial=='mid' else n
    mode,rhs={'s':('standard','auto'),'w':('weighted','auto'),'d':('standard','off')}.get(trial,('dense','off'))
    orig=model.b.sweep.solve
    tmp=Path(os.environ['R'])
    idx=0;checks=[]
    def hook(fac,b,*args,**kw):
        nonlocal idx
        def path(k):return tmp/('m'+case+str(idx)+k+'.npz')
        start=b.copy()
        x=orig(fac,b,*args,**kw)
        if mode!='dense':
            np.savez(path(trial),x=x,b=start)
        elif trial=='lu':
            for k in ['s','w','d']:
                with np.load(path(k)) as g:
                    assert np.array_equal(g['b'],start)
                    y=g['x']
                ph,eq=fac.backward_errors_by_column(y,start,start-fac.a@y)
                checks.append(dict(trial=k,batch=idx,cols=len(ph),physical=float(max(ph)),eq=float(max(eq)),
                                misses=int(np.count_nonzero((ph>1.e-12)|(eq>1.e-12)))))
        idx+=1
        return x
    with patch.object(model.b.sweep,'solve',hook):
        a,r=mono(case,n,root['f'],angles,mode,rhs)
    assert idx==4
    r.update(checks=checks,trial=trial)
    with open(str(key)+'-'+trial+'.json','x') as out:json.dump(r,out,indent=1)
    np.savez_compressed(str(key)+'-'+trial+'.npz',fields=a,angles=angles)
    print(case,trial,r['cond'],r['gate'],r['seconds'],flush=True)
if __name__=='__main__':measure(*sys.argv[1:])
