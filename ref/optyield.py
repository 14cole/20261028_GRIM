"""One shunt resistance, air spacer, PEC. Independent closed-form rankings.
Only the first spacer lobe is used. Each tuple is judged across EVERY requested
frequency and polarization against a single reflection limit.
"""
from pathlib import Path
import json,math,itertools,numpy as np
from scipy.integrate import quad
Z=376.730313668
S=2*math.pi*.0254/.299792458
def physical(f,angle,p):
    c=math.cos(math.radians(angle))
    return S*f*c,Z/c if p=='te' else Z*c

def one(r,t,rs,ts,limit,fields):
    # Squared reflection is increasing in cot^2(kd). At fixed thickness its
    # conductance minimum is sqrt(1+cot^2), so endpoints give the support peak.
    R0,R1=r*(1-rs),r*(1+rs)
    T0,T1=t*(1-ts),t*(1+ts)
    a=10**(limit/10.)
    def db(R,T,k,z):
        b=1/math.tan(k*T)
        g=z/R
        # Validate admittance formula against reflected wave recursion.
        d=((1-g)**2+b*b)/((1+g)**2+b*b)
        p=-np.exp(-2j*k*T)
        g0=-g/(2+g)
        d2=abs(g0+(1+g0)**2*p/(1-g0*p))**2
        assert abs(d-d2)<1e-13
        return 10*math.log10(d)
    assert all(0<k*T0<k*T1<math.pi for k,_ in fields)
    worst=max(db(R,T,k,z) for R,T in itertools.product([R0,R1],[T0,T1]) for k,z in fields)
    nominal=max(db(r,t,k,z) for k,z in fields)
    def pass_width(R):
        low,high=T0,T1
        for k,z in fields:
            g=z/R
            b2=(a*(1+g)**2-(1-g)**2)/(1-a)
            if b2<=0:return 0.
            w=math.atan(math.sqrt(b2))
            low=max(low,(math.pi/2-w)/k)
            high=min(high,(math.pi/2+w)/k)
        return max(0,high-low)/(T1-T0)
    def pass_R(T):
        low,high=R0,R1
        for k,z in fields:
            U=(1+a)/(1-a)
            delta=U*U-1.-1/math.tan(k*T)**2
            if delta<=0:return 0.
            v=math.sqrt(delta)
            low=max(low,z/(U+v))
            high=min(high,z/(U-v))
        return max(0,high-low)/(R1-R0)
    def average(fn,x,y):return quad(fn,x,y,points=np.linspace(x,y,49),epsabs=1e-9,epsrel=1e-9,limit=500)[0]/(y-x)
    yield_R=average(pass_width,R0,R1) if R1>R0 else pass_width(r)
    yield_T=average(pass_R,T0,T1) if R1>R0 else yield_R
    return dict(r=r,t=t,nominal=nominal,worst=worst,gap=worst-limit,fail=100*(1-yield_R),integration_diff=100*abs(yield_R-yield_T))
def design(name,angle,pol,fs,rngR,rngT,rt,tt,limit):
    rs,ts=rt*.01,tt*.01
    fields=[physical(f,angle,p) for f in fs for p in (['te','tm'] if pol=='both' else [pol])]
    range1=lambda o:[round(o[0]+i*o[2],12) for i in range(round((o[1]-o[0])/o[2])+1)]
    a=[one(r,t,rs,ts,limit,fields) for r,t in itertools.product(range1(rngR),range1(rngT))]
    return dict(name=name,angle=angle,pol=pol,fs=fs,R=rngR,T=rngT,rt=rt,tt=tt,limit=limit,rows=a)
plans=[
 ('closed',23.,'both',[8.7,9.45,10.72],[345.,405.,15.],[.311,.343,.016],0.,16.,-14.6),
 ('wide',32.,'both',[8.7,9.45,10.72],[339.,423.,21.],[.335,.375,.02],24.,9.,-12.5),
 ('tight',14.,'te',[8.7,9.45,10.72],[378.,414.,9.],[.306,.322,.008],14.,11.,-15.1),
 ('tm',36.,'tm',[8.7,9.45,10.72],[261.,313.,13.],[.36,.4,.02],25.,10.,-15.5),
]
if __name__=='__main__':
 out=[]
 for args in plans:
    x=design(*args);out.append(x)
    print(x['name'],'max cross-check pp',max(j['integration_diff'] for j in x['rows']))
    for metric in ('nominal','gap','fail'):
        print(metric,[(j['r'],j['t'],round(j[metric],6)) for j in sorted(x['rows'],key=lambda j:j[metric])[:4]])
 Path('cases/optyield.json').write_text(json.dumps(dict(plans=out,assess='Compare the discrete maximum against rectangular support, and failure probability separately. Compare the complete ranking to an independent rescore on its actual trial set. Changing Keep best must not change an achieved winner. Verify uses fresh seeds and applies the selected grid point.',seeds=list(range(81107,81123)),budgets=[16,64,256,1024]),indent=2))
