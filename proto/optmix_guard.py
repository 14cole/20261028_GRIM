"""Refenv. Validate the best of a finite binary recipe pool against thickness uncertainty.
Scope: arithmetic volume mixing, ingredients share one positive loss tangent
for both properties, one normal-incidence PEC frequency, no interior sheets.
"""
import json,time,sys
from pathlib import Path
sys.path.insert(0,str(Path('ref').resolve()))
from t2 import I,iv
from scipy.optimize import minimize_scalar
import numpy as np

def upper(E,M,l,d,f,tol,lower,max_boxes=3000):
    # v=2*phase. R=(Q-2)/(Q+2), Q=(A cosh(l*v)+B cos(v))/sinh(l*v).
    # D is dQ/dv times positive sinh(l*v)^2. Each box with D of
    # determined sign reduces to one endpoint, even near a sharp peak.
    z=iv.sqrt(I(M)/I(E))
    A,B=z+1/z,1/z-z
    L=I(l)
    def evalv(v):
        r=iv.exp(L*v)
        ch,sh=(r+1/r)/2,(r-1/r)/2
        derivative=-L*A-B*(iv.sin(v)*sh+L*iv.cos(v)*ch)
        Q=(A*ch+B*iv.cos(v))/sh
        return derivative,(Q-2)/(Q+2)
    v0=4*iv.pi*I(f)*10**9/299792458*I('.0254')*I(d)*iv.sqrt(I(E)*I(M))
    lo,hi=(v0*(1-I(tol))).a,(v0*(1+I(tol))).b
    stack=[(lo,hi)]
    threshold=iv.power(10,(I(lower)+I('0.0000001'))/10).a
    count=0
    while stack:
        count+=1
        if count>max_boxes:raise ArithmeticError
        lo,hi=stack.pop()
        D,p=evalv(I([lo,hi]))
        if D.a>0:p=evalv(hi)[1]
        elif D.b<0:p=evalv(lo)[1]
        if p.b<=threshold:continue
        mid=((lo+hi)/2).a
        if mid<=lo or mid>=hi:raise ArithmeticError
        stack.extend([(lo,mid),(mid,hi)])
    return lower+1.01e-7

def best(j,x,limit,step=.1):
    # The witness at each material is strictly feasible, including box boundaries.
    x=np.asarray(x,dtype=float)
    bounds=j['bounds']
    assert np.all((x>=bounds[0][0]-1e-12)&(x<=bounds[0][1]+1e-12))
    assert np.all((1-x>=bounds[1][0]-1e-12)&(1-x<=bounds[1][1]+1e-12))
    e,m=np.array(j['a'])[:,None]*x+np.array(j['b'])[:,None]*(1-x)
    f,=j['f']
    d,l,tol=j['d'],j['l'],j['tol']
    assert f>0 and d>0 and l>0 and 0<tol<1 and min(e)>0 and min(m)>0
    scales=np.linspace(np.nextafter(1-tol,1.),np.nextafter(1+tol,1.),4097)
    lower=[]
    checks=[]
    start=time.process_time()
    for E,M in zip(e,m):
        # Fast scan for a realizable witness. Never assume this grid certifies a peak.
        q=np.sqrt(M/E)
        p=np.sqrt(E*M)*2*np.pi*f*1e9/299792458*.0254*d*scales
        Z=1j*q*np.tan((1-1j*l)*p)
        i=np.argmax(abs((Z-1)/(Z+1)))
        left,right=scales[max(0,i-1)],scales[min(i+1,len(scales)-1)]
        def neg(s):
            z=1j*q*np.tan((1-1j*l)*p[i]*(s/scales[i]))
            return -abs((z-1)/(z+1))
        t=min([scales[i],minimize_scalar(neg,bounds=(left,right),method='bounded',options=dict(xatol=1e-12)).x],key=neg)
        assert 1-I(tol)<=I(t)<=1+I(tol)
        y=iv.sqrt(I(M)/I(E))
        a=2*iv.pi*I(f)*10**9/299792458*I('.0254')*I(d)*iv.sqrt(I(M)*I(E))*I(t)
        r=iv.exp(2*I(l)*a)
        A=(y+1/y)*(r+1/r)/2+(1/y-y)*iv.cos(2*a)
        lower.append(float((10*iv.log10((A-(r-1/r))/(A+(r-1/r)))).a)-1e-9)
        checks.append(t)
    # Process all ties within resolution. A winner need not be unique.
    k=int(np.argmin(lower))
    try:ub=upper(e[k],m[k],l,d,f,tol,lower[k])
    except (AssertionError,ArithmeticError):return dict(verdict='unresolved')
    if ub-min(lower)>step:return dict(verdict='unresolved')
    return dict(x=float(x[k]),best_lower=min(lower),incumbent_upper=ub,
        gap_db=ub-min(lower),unexcluded=sum(1 for v in lower if v<=ub),
        verdict='pass' if ub<=limit else 'fail' if min(lower)>limit else 'unresolved',
        supplied=len(x),seconds=time.process_time()-start)
if __name__=='__main__':
    j=json.load(open('cases/optmix400.json'))
    result=best(j,j['proposals'],-13)
    print('400',result,flush=True)
    assert result['verdict']=='pass' and result['gap_db']<.003
    for i,j in enumerate(json.load(open('cases/optmix.json'))['robust']):
        ref=sorted(j['results'],key=lambda r:r['peak'])
        target=round(.5*(ref[0]['upper']+ref[1]['lower']))
        result=best(dict(j,bounds=[[0,1],[0,1]]),[.5,0,1],target)
        print('short',i,result,flush=True)
        assert result['verdict']=='pass' and result['x']==ref[0]['x']
