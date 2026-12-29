"""Independent T2 expectation generator. refenv/bin/python ref/t2.py"""
import json,itertools
from pathlib import Path
import numpy as np
from scipy.optimize import differential_evolution
from mpmath import iv
iv.dps=40
I=iv.mpf
C=299792458
Z0=376.730313412
F=9.371
def qwave(e,m,shift=1):
    return C/(4*F*1e9*.0254*np.sqrt(m*e)*shift)
def db(z):
    return 20*np.log10(np.maximum(abs(z),1e-150))
def response(c,p,f):
    # Standing fields (E,H*Z0), initialized to PEC. Magnetic layer allowed.
    p=np.asarray(p).reshape(-1,3,*np.shape(p)[1:])
    E,H=0.,1.
    for i,(d,e,m,loss) in reversed(list(enumerate(c['layers']))):
        t,a,b=p[i%len(p)]
        z=np.sqrt(m*b/(e*a))
        x=2*np.pi*f*1e9*.0254/C*d*t*np.sqrt(m*b*e*a)*(1-1j*loss)
        E,H=E*np.cos(x)+1j*z*H*np.sin(x),H*np.cos(x)+1j*E/z*np.sin(x)
    if c['R']: H+=E*Z0/c['R']
    return (E-H)/(E+H)
def identity(c):
    # Independent travelling-wave recursion at nominal
    for f in c['GHz']:
        r,z=-1.,0.
        for d,e,m,l in reversed(c['layers']):
            q=np.sqrt(m/e)
            g=(z-q)/(z+q)
            r=(g+r)/(1+g*r)*np.exp(-4j*np.pi*f*1e9*.0254/C*d*np.sqrt(m*e)*(1-1j*l))
            z=q
        h=(1-r)/z+(1+r)*(Z0/c['R'] if c['R'] else 0)
        assert abs((1+r-h)/(1+r+h)-response(c,[1,1,1],f))<1e-9
def ivshort(c):
    # Lossless layers: A_12 imaginary, invariant determinant 1. A sign change
    # brackets a zero, so input short and exact |r|=1, including shunt sheet.
    def sign(s):
        u,v=I(0),I(1)
        for d,e,m,l in reversed(c['layers']):
            assert l==0
            z=iv.sqrt(I(m)/I(e))
            a=2*iv.pi*I(F)*10**9*I('0.0254')/C*I(d)*s*iv.sqrt(I(e)*I(m))
            u,v=u*iv.cos(a)+z*v*iv.sin(a),v*iv.cos(a)-u/z*iv.sin(a)
        return u
    s=c['shift']
    a,b=s-1e-9,s+1e-9
    assert abs(s-1)+1e-8<c['tol'][0] and F in c['GHz'] and sign(a)*sign(b)<0
    return a,b
def certify(c,best):
    # Coupled electric and magnetic loss tangents. In terms of real x and z,
    # Zin/Z0 = z (sinh(2lx)+i sin(2x))/(cosh(2lx)+cos(2x)).
    # For fixed x, |r|^2 increases with A=(z+1/z)cosh(2lx)+(1/z-z)cos(2x),
    # convex in log(z). Enclose both ends of the feasible z interval.
    d,e,m,l=c['layers'][0]
    assert not c['R'] and len(c['layers'])==1 and l>0
    t,a,b=map(I,c['tol'])
    q=iv.sqrt(I(m)/e)
    def power(x,z):
        r=iv.exp(2*l*x)
        A=(z+1/z)*(r+1/r)/2+(1/z-z)*iv.cos(2*x)
        return (A-(r-1/r))/(A+(r-1/r))
    T,A,B,f=map(I,best)
    def k(f):return 2*iv.pi*f*10**9*I('0.0254')/C*I(d)*iv.sqrt(I(e)*I(m))
    for s,w in zip((T,A,B),(t,a,b)):
        assert s>=1-w and s<=1+w
    low=(10*iv.log10(power(k(f)*T*iv.sqrt(A*B),q*iv.sqrt(B/A)))).a
    target=low+I('0.002')
    # Each box encloses u=t sqrt(ab). Necessary bounds follow from
    # u*y=t*b, u/y=t*a, y=sqrt(b/a). Binary subdivision of dyadic endpoints.
    count=0
    for f in c['GHz']:
        K=k(I(f))
        todo=[(((1-t)*iv.sqrt((1-a)*(1-b))).a,((1+t)*iv.sqrt((1+a)*(1+b))).b)]
        while todo:
            left,right=todo.pop()
            count+=1
            u=I([left,right])
            lo=max(iv.sqrt((1-b)/(1+a)).a,((1-t)*(1-b)/u).a,(u/((1+t)*(1+a))).a)
            hi=min(iv.sqrt((1+b)/(1-a)).b,((1+t)*(1+b)/u).b,(u/((1-t)*(1-a))).b)
            if max(power(K*u,q*y).b for y in (lo,hi))>iv.power(10,target/10).a:
                mid=((left+right)/2).a
                assert mid>left and mid<right and count<100000
                todo.extend([(left,mid),(mid,right)])
    return dict(lower=float(low)-1e-10,upper=float(target.b)+1e-10,boxes=count)
def optimize(c,per=False):
    # Multiple independent differential evolution starts with explicit corner check
    tol=c['tol']*(len(c['layers']) if per else 1)
    bounds=[(np.nextafter(1-x,1),np.nextafter(1+x,1)) for x in tol]
    results=[]
    for f in c['GHz']:
        fun=lambda p:-abs(response(c,p,f))
        if not per:
            corners=np.array(list(itertools.product(*bounds)))
            p=corners[fun(corners.T).argmin()]
            results.append([float(db(-fun(p))),*p,f])
        for seed in range(71249,71249+(9 if per else 3)):
            res=differential_evolution(fun,bounds,seed=seed,vectorized=True,updating='deferred',popsize=12,maxiter=400,tol=1.e-10,polish=True)
            p=np.clip(res.x,*zip(*bounds))
            results.append([float(db(-fun(p))),*p,f])
    best=max(results)
    return dict(db=best[0],scales=best[1:-1],freq=best[-1],runs=[r[0] for r in results])
def single(name,e,m,l,d,tol,fs=[F]):
    c=dict(name=name,layers=[[d,e,m,l]],R=None,GHz=fs,tol=tol)
    identity(c)
    r=optimize(c)
    return {**c,**r,**certify(c,[*r['scales'],r['freq']])}
def mirror(n,shift=1.03113,ratio=4):
    return [[qwave(e,1.21,shift),e,1.21,0] for e in [1.69,1.69*ratio**2]*n]
def make():
    for i,(e,m,l,d,t) in enumerate([(3.8,1,.18,.154,[.08,.16,.07]),(17,1.8,.024,1.56,[.05,.08,.0]),(2,4,.1,.27,[0.,.87,.64]),(8,1.1,.002,4.1,[.65,.23,.39]),(4.2,1,.27,.122,[.22,.11,.09]),(22,1.2,.015,.77,[.075,0,.02])]):
        yield single('S'+str(i),e,m,l,d,t,[1.04,4.2,F,12.55,24.1,48.7] if i==4 else [F])
    for i,(n,s,r,t) in enumerate([(2,1.03113,4,[.07,.04,.04]),(4,.97335,4,[.06,0,0]),(5,1.01566,4,[.05,.03,.04]),(6,.96213,3,[.09,.12,.02]),(8,1.01371,2,[.08,.05,.04]),(7,.95519,4,[.13,0,0]),(9,.98096,3,[.05,.03,.06]),(10,1.04783,3,[.12,.02,.04])]):
        c=dict(name='M'+str(i),layers=mirror(n,s,r),shift=s,R=391.,GHz=[F],tol=t)
        identity(c)
        yield {**c,'lower':0.,'upper':0.,'root':ivshort(c),'nominal':float(db(response(c,[1,1,1],F)))}
    for i,layers in enumerate([[[.051,8,1,.08],[.499,5.81,1.3,.01],[.027,3,2,.13]],[[.123,4,2,.08],[.755,8,1,.11]],mirror(2,.97789,3),mirror(4,1.01792,3)]):
        c=dict(name='L'+str(i),layers=layers,R=391. if i>=2 else None,GHz=[F],tol=[.084,.045,.016],independent=True)
        identity(c)
        yield {**c,**optimize(c,True)}
if __name__=='__main__':
    objs=[]
    for c in make():
        print(c['name'],c.get('db'),c.get('lower'),c.get('boxes'),flush=True)
        objs.append(c)
    Path('cases/t2.json').write_text(json.dumps(objs,indent=1)+'\n')
