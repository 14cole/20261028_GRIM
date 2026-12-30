"""Controlled test of the fit, not an electromagnetic solution of a fastener."""
from pathlib import Path
import csv, sys
import numpy as np
from scipy.special import erfcx
from scipy.optimize import newton
from ghost_backend.bor import fastener as ft
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'reference'))
from plug import tm_mode
K=2*np.pi
angles=np.arange(86.)
check=np.where(np.isin(angles,ft.CHECK_LOOKS))[0]
size=.12
limit=ft.MISFIT+ft.MISFIT_PER_WAVELENGTH*size
eps=8-.05j
# k * h * q - atan(eps * sqrt(n^2-1)/q) = 0 from a shorted TM slab
q0=np.sqrt(8-1.5**2)
height=np.arctan2(8*np.sqrt(1.5**2-1),q0)/(K*q0)
def eq(n):
    q=np.sqrt(eps-n*n)
    return K*height*q-np.arctan(eps*np.sqrt(n*n-1)/q)
physical=newton(eq,1.5-.01j,tol=1e-13)
assert abs(physical-tm_mode(height,eps))<1.e-10
sets={'regular':np.array([2.,2+1/3,2+2/3,3.])+size,'uneven':np.array([2,2.23,2.61,3.11])+size}
def front(radii,pol):
    # dc illumination term only, independently evaluated with erfcx.
    s=np.sin(np.deg2rad(angles));c=np.cos(np.deg2rad(angles));q=np.sqrt(eps-s*s)
    a=1j*q/eps*np.tan(K*height*q) if pol=='VV' else q/(1j*np.tan(K*height*q))
    x=K*radii[:,None]
    w=np.sqrt(.5j*x)
    v=np.sqrt(1j*x*(1-s))
    return (1+np.exp(-1j*x*(1-s))*(a*erfcx(a*w)/c-erfcx(v))/(2*np.sqrt(s+2/(np.pi*x))))**2,a
def hypotheses():
    for nr in [*np.round(np.arange(1.,3.101,.01),2),physical]:
        for spreading in ([0,1] if nr in (physical,1.5,3.) else [0]):
            for scale in (0,.01,.10,.30,.50):
                for phase in (0,90,180,270):
                    if scale==0 and phase!=0:continue
                    yield nr,spreading,scale,phase
def trial(kind,pol):
    radii=sets[kind]; nr,power,amp,phase=map(np.array,zip(*hypotheses()))
    x=.12+2.16
    b,adm=front(radii,pol)
    v=np.exp(-2j*K*nr[:,None]*(radii-radii[0]))*(radii[0]/radii)**power[:,None]
    wave=amp*np.exp(1j*np.radians(phase))
    held=wave*np.exp(-2j*K*nr*(x-radii[0]))*(radii[0]/x)**power
    # Assemble the exact linear map of the production function on the basis vectors.
    basis=np.eye(len(radii),dtype=complex)
    w=np.array([ft.endless_skin(np.broadcast_to(u[:,None],b.shape),radii,K,angles,adm)[0] for u in basis])
    assert np.max(abs(np.sum(w*b,axis=0)-1))<1e-9
    answer=1+(wave[:,None]*v)@w
    db=20*np.log10(abs(answer))
    # Misfit with known front term zeroed is homogeneous in the complex disturbance.
    errs=np.zeros((len(nr),len(check)))
    for n in np.unique(nr):
        for exp in np.unique(power[nr==n]):
            ids=(nr==n)&(power==exp);i=np.flatnonzero(ids)[0]
            _,mis=ft.endless_skin(np.broadcast_to(v[i,:,None],(4,len(check))),radii,K,angles[check],adm[check])
            errs[ids]=amp[ids,None]*mis
    ratio=np.linalg.norm(errs,axis=1)/np.linalg.norm(answer[:,check],axis=1)
    held_front,_=front(np.array([x]),pol)
    held_error=np.linalg.norm((1-answer[:,check])*held_front[:,check]+held[:,None],axis=1)/np.linalg.norm(held_front[:,check])
    rows=[]
    for i in range(len(nr)):
        worst=int(abs(db[i]).argmax())
        rows.append(dict(radii=kind,channel=pol,real_index=round(nr[i].real,10),imag_index=round(nr[i].imag,10),
            spread=power[i],strength=amp[i],phase=phase[i],misfit=ratio[i],accepted=ratio[i]<=limit,
            nbad=int(sum(abs(db[i])>3)),theta=angles[worst],level=abs(answer[i,worst]),error_db=db[i,worst],
            magnitude_pct=100*abs(abs(answer[i,worst])-1),complex_pct=100*abs(answer[i,worst]-1),
            held_predict_pct=100*held_error[i]))
        if nr[i] in [physical,1.5,1.1] or i%150==0:
            y=b+wave[i]*v[i,:,None]
            actual,mis=ft.endless_skin(y,radii,K,angles,adm)
            test=np.linalg.norm(mis[check])/np.linalg.norm(actual[check])
            assert abs(test-ratio[i])<1e-9 and np.max(abs(actual-answer[i]))<1e-9
    return rows
def main():
    print('layer',height,'physical n',physical,'threshold',limit)
    rows=[]
    for name in sets:
        for pol in ['VV','HH']:
            a=trial(name,pol);rows+=a
            missed=[r for r in a if r['accepted'] and r['nbad']]
            print(name,pol,len(a),'accepted with a miss',len(missed))
            if missed:print('worst',max(missed,key=lambda x:abs(x['error_db'])))
            for spread in (0,1):
                cases=[r for r in a if r['imag_index'] and r['spread']==spread and r['phase']==180 and r['strength']==.5]
                print('physical',cases[0])
    name=root/'synthetic.csv'
    with name.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader()
        for row in rows:w.writerow({k:f'{v:.12g}' if isinstance(v,float) else v for k,v in row.items()})
if __name__=='__main__':main()
