"""FREDDY's search with shared scales against an own transmission-line calculation on a dense grid. argv: seed seconds [maxtol]"""
import sys, time, numpy as np
from ibc.compute import LoadedLayer, ConstantMaterial, UncertaintyConfig
from ibc.worst_case import SharedBox, Scattering, highest
C0=299792458.0; E0=8.8541878128e-12; M0=4e-7*np.pi; M0=1.25663706212e-6; ETA=np.sqrt(M0/E0)
def own(stack, f, ang, pol, metric, ts, es, ms):
    """stack from the front: ('sheet', R) or (d, eps, mu); arrays of scales. returns reflection dB"""
    w=2*np.pi*f*1e9; k0=w/C0; s2=np.sin(np.radians(ang))**2; c=np.cos(np.radians(ang))
    z0=ETA/c if pol=='te' else ETA*c
    y=np.full(np.shape(ts), np.inf, complex) if metric=='metal_loss_db' else np.full(np.shape(ts), 1/z0, complex)
    zin = np.zeros(np.shape(ts), complex) if metric=='metal_loss_db' else np.full(np.shape(ts), z0, complex)
    for lay in reversed(stack):
        if lay[0]=='sheet':
            zin = zin*lay[1]/(zin+lay[1]); continue
        d,e,m=lay; e=e*es; m=m*ms
        kz=k0*np.sqrt(e*m-s2+0j); kz=np.where(kz.imag>0,-kz,kz)
        kz=np.where(np.abs(kz)<1e-9*k0, 1e-9*k0, kz)
        z = w*M0*m/kz if pol=='te' else kz/(w*E0*e)
        t=np.tan(kz*d*ts)
        zin = z*(zin+1j*z*t)/(z+1j*zin*t)
    g=(zin-z0)/(zin+z0)
    return 20*np.log10(np.maximum(np.abs(g),1e-15))
def brute(stack,f,ang,pol,metric,half):
    act=[h>0 for h in half]; n=[49 if a else 1 for a in act]
    lo=np.array([-1.0*a for a in act]); hi=np.array([1.0*a for a in act])
    best=-1e9
    ax=[np.linspace(l,h,k) for l,h,k in zip(lo,hi,n)]
    P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
    v=own(stack,f,ang,pol,metric,1+half[0]*P[:,0],1+half[1]*P[:,1],1+half[2]*P[:,2])
    order=np.argsort(-v)[:1]
    # refine around several separate best points
    starts=[]; 
    for i in np.argsort(-v)[:400]:
        if all(np.abs(P[i]-s).max()>.1 for s in starts): starts.append(P[i])
        if len(starts)>=4: break
    for s in starts:
        r=2/48
        for _ in range(8):
            ax=[np.clip(np.linspace(c-r,c+r,9),-1,1) if a else np.array([0.]) for c,a in zip(s,act)]
            Q=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
            q=own(stack,f,ang,pol,metric,1+half[0]*Q[:,0],1+half[1]*Q[:,1],1+half[2]*Q[:,2]); j=q.argmax(); s=Q[j]; best=max(best,q[j]); r/=3
    return best
if __name__=='__main__':
    rng=np.random.default_rng(int(sys.argv[1])); end=time.time()+float(sys.argv[2]); mt=float(sys.argv[3]) if len(sys.argv)>3 else 30
    n=0; miss=[]; over=[]
    while time.time()<end:
        nl=rng.integers(1,5); stack=[]; layers=[]
        for i in range(nl):
            if rng.random()<.25 and (i==0 or stack[-1][0]!='sheet') :
                R=float(np.exp(rng.uniform(np.log(50),np.log(3000)))); stack.append(('sheet',R)); layers.append(LoadedLayer(0.,False,0.,None,None,True,R))
            else:
                e=np.exp(rng.uniform(0,np.log(20))); tan=rng.choice([0,0.001,0.02,.1,.5,1.]); m=rng.choice([1,1,1,1.5,3,6]); tm=rng.choice([0,.05,.5]) if m>1 else 0
                eps=complex(e,-e*tan); mu=complex(m,-m*tm); d=float(np.exp(rng.uniform(np.log(.0003),np.log(.012))))
                stack.append((d,eps,mu)); layers.append(LoadedLayer(d,False,0.,ConstantMaterial(eps,mu),None))
        if all(s[0]=='sheet' for s in stack): continue
        pct=[float(rng.choice([0,1,3,5,10,20,mt])) for _ in range(3)]
        if not any(pct): continue
        cfg=UncertaintyConfig(True,*pct); half=np.array(pct)/100
        f=np.sort(rng.uniform(2,18,3)); ang=float(rng.choice([0,0,20,45,60,75,85,89])); pol=str(rng.choice(['te','tm'])); metric=str(rng.choice(['metal_loss_db','air_loss_db']))
        box=SharedBox(list(f),layers,cfg); ev=Scattering(list(f),[ang],pol,box,metric)
        v,p=highest(ev,range(3),box.starts)
        for i in range(3):
            b=brute(stack,f[i],ang,pol,metric,half); n+=1
            sc=box.scales(p[i]); chk=own(stack,f[i],ang,pol,metric,*sc)
            if abs(chk-v[i])>1e-6: over.append((chk-v[i],stack,f[i],ang,pol,metric,pct))
            if b>v[i]+.02: miss.append((b-v[i],v[i],stack,f[i],ang,pol,metric,pct))
    print('points',n,'missed by >0.02 dB:',len(miss),'>0.5:',sum(m[0]>.5 for m in miss),'>3:',sum(m[0]>3 for m in miss),' value not reproduced:',len(over))
    for m in sorted(miss,key=lambda m:-m[0])[:12]: print('missed %.2f dB (found %.2f)'%m[:2], [tuple(np.round(x,5) if not isinstance(x,str) else x for x in s) for s in m[2]], 'f %.4f ang %g %s %s tol %s'%m[3:])
    for o in over[:5]: print('NOT REPRODUCED',o)
