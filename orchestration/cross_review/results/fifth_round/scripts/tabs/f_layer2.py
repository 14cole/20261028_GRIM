"""Per-layer tolerances: FREDDY's search against an own calculation with an own global search. argv: seed seconds samples"""
import sys, time, numpy as np
from ibc.compute import LoadedLayer, ConstantMaterial
from ibc.worst_case import LayerBox, Scattering, highest, highest_of_grid
from ibc.tolerance_analysis import PreparedStudy, Parameter
from ibc.robust_design import bound_scenarios
from f_shared import C0,E0,M0,ETA
INCH=.0254
def own(stack, par, dev, f, ang, pol, metric='metal_loss_db'):
    """dev (n, p) deviations; par list of (layer, key, width)"""
    n=len(dev); w=2*np.pi*f*1e9; k0=w/C0; s2=np.sin(np.radians(ang))**2; c=np.cos(np.radians(ang)); z0=ETA/c if pol=='te' else ETA*c
    zin=np.zeros(n,complex)
    for i in reversed(range(len(stack))):
        lay=stack[i]; sh={k:dev[:,j]*wd for j,(l,k,wd) in enumerate(par) if l==i}
        if lay[0]=='sheet':
            R=lay[1]+sh.get('sheet_resistance',0); zin=zin*R/(zin+R); continue
        d=lay[0]+sh.get('thickness',0)*INCH
        e=lay[1]+sh.get('eps_real',0)+1j*sh.get('eps_imag',0); m=lay[2]+sh.get('mu_real',0)+1j*sh.get('mu_imag',0)
        kz=k0*np.sqrt(e*m-s2+0j); kz=np.where(kz.imag>0,-kz,kz); z=w*M0*m/kz if pol=='te' else kz/(w*E0*e); t=np.tan(kz*d); zin=z*(zin+1j*z*t)/(z+1j*zin*t)
    return 20*np.log10(np.maximum(np.abs((zin-z0)/(zin+z0)),1e-15))
def search(fun, p, rng):
    X=np.vstack((rng.uniform(-1,1,(6000,p)), np.sign(rng.uniform(-1,1,(3000,p))), np.where(rng.random((3000,p))<.5, np.sign(rng.uniform(-1,1,(3000,p))), rng.uniform(-1,1,(3000,p)))))
    v=fun(X); best=-1e9; at=None
    idx=np.argsort(-v)[:60]
    for r in (.3,.1,.03,.01,.003):
        Y=np.clip(X[idx][:,None]+r*rng.normal(size=(len(idx),40,p))*(rng.random((len(idx),40,p))<max(.35,1.5/p)),-1,1); u=fun(Y.reshape(-1,p)).reshape(len(idx),40)
        b=u.argmax(1); cur=v[idx]; up=u[np.arange(len(idx)),b]
        X=np.where((up>cur)[:,None],Y[np.arange(len(idx)),b],X[idx]); v=np.maximum(cur,up); idx=np.argsort(-v)[:30]
        if v.max()>best: best=v.max(); at=X[v.argmax()].copy()
        for _ in range(6):
            Y=np.clip(X[idx][:,None]+r*rng.normal(size=(len(idx),40,p))*(rng.random((len(idx),40,p))<max(.35,1.5/p)),-1,1); u=fun(Y.reshape(-1,p)).reshape(len(idx),40); b=u.argmax(1); cur=v[idx]; up=u[np.arange(len(idx)),b]
            X=np.where((up>cur)[:,None],Y[np.arange(len(idx)),b],X[idx]); v=np.maximum(cur,up); idx=np.argsort(-v)
            if v.max()>best: best=v.max(); at=X[v.argmax()].copy()
    return best, at
if __name__=='__main__':
    rng=np.random.default_rng(int(sys.argv[1])); end=time.time()+float(sys.argv[2]); samples=int(sys.argv[3])
    n=0; miss=[]; bad=[]; case=[]
    while time.time()<end:
        nl=rng.integers(1,5); stack=[]; layers=[]; par=[]; params=[]
        for i in range(nl):
            if rng.random()<.35 and (i==0 or stack[-1][0]!='sheet'):
                R=float(np.exp(rng.uniform(np.log(80),np.log(2000)))); stack.append(('sheet',R)); layers.append(LoadedLayer(0.,False,0.,None,None,True,R))
                b=float(rng.choice([0,5,10,20,30]));
                if b: params.append(Parameter(i,'sheet_resistance',b,'%','Uniform','',0.)); par.append((i,'sheet_resistance',R*b/100))
            else:
                e=np.exp(rng.uniform(0,np.log(16))); tan=rng.choice([0,0.005,.05,.3]); m=rng.choice([1,1,2,4]); tm=rng.choice([.05,.4]) if m>1 else 0
                eps=complex(e,-e*tan); mu=complex(m,-m*tm); d=float(np.exp(rng.uniform(np.log(.0005),np.log(.010))))
                stack.append((d,eps,mu)); layers.append(LoadedLayer(d,False,0.,ConstantMaterial(eps,mu),None))
                for key,nom in (('thickness',d/INCH),('eps_real',e),('eps_imag',e*tan),('mu_real',m if m>1 else 0),('mu_imag',m*tm)):
                    b=float(rng.choice([0,3,8,15,30]))
                    if b and nom>0: params.append(Parameter(i,key,b,'%','Uniform','',0.)); par.append((i,key,nom*b/100))
        if not params or all(s[0]=='sheet' for s in stack): continue
        f=sorted(rng.uniform(2,18,4)); ang=[float(rng.choice([0,30,60,80]))]; pol=str(rng.choice(['te','tm']))
        try: st=PreparedStudy(layers,list(f),ang,[pol],params)
        except ValueError as e: bad.append(str(e)); continue
        sc=bound_scenarios(samples,len(params),1)
        ev=Scattering(list(f),ang,pol,LayerBox(st,sc)); v,p=highest(ev,range(4),sc)
        fixed=np.array([st.response(x)[0,0] for x in sc]).max(axis=0)
        for i in range(4):
            chk=own(stack,par,p[i][None],f[i],ang[0],pol)[0]
            if abs(chk-v[i])>1e-6: bad.append(('NOT REPRODUCED',chk-v[i]))
            b,at=search(lambda X: own(stack,par,X,f[i],ang[0],pol),len(par),rng); n+=1; grim=float(ev(np.array([i]),np.asarray(at)[None,None,:])[0,0])
            case.append((b-v[i],v[i]-fixed[i],len(par)))
            if b>v[i]+.05: miss.append((b-v[i],v[i],fixed[i],len(par),stack,[(l,k,float(np.round(np.max(w),6))) for l,k,w in par],f[i],ang[0],pol,'FREDDY itself at that place %.3f dB'%grim,'place',np.round(at,3).tolist()))
    case=np.array(case)
    print('points',n,'missed >0.05 dB:',len(miss),'>0.5:',sum(m[0]>.5 for m in miss),'; search above the fixed cases by up to %.2f dB'%case[:,1].max(),' problems',len(bad),bad[:2])
    for m in sorted(miss,key=lambda m:-m[0])[:8]: print('missed %.2f dB (found %.2f, cases %.2f) p=%d'%m[:4],[tuple(np.round(x,5) if not isinstance(x,str) else x for x in s) for s in m[4]],m[5:])
