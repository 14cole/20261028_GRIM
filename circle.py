"""Independent two-interface cylindrical series and forced compressed controls."""
import os,sys,hashlib,json
import numpy as np
from scipy import special as b
from probe import ROOT,build_geometry_snapshot,parse_geometry
import trial,localfix
from pathlib import Path
eps=np.array([1.,3.4-.08j,100.],complex)
k=2*np.pi*1e9/299792458.*np.sqrt(eps)
r,s=.100,.045

def series(end):
    field=[]
    for beta in (eps,np.ones(3)):
        back=0j
        for n in range(end+1):
            def pair(region,radius,f,df):
                t=k[region]*radius
                return np.array([f(n,t),k[region]/beta[region]*df(n,t)])
            j=pair(0,r,b.jv,b.jvp)
            a=np.zeros((4,4),complex)
            a[:2,0]=pair(0,r,b.hankel2,b.h2vp)
            for col,(f,df) in enumerate(((b.jv,b.jvp),(b.yv,b.yvp)),start=1):
                a[:2,col]=-pair(1,r,f,df)
                a[2:,col]=pair(1,s,f,df)
            a[2:,3]=-pair(2,s,b.jv,b.jvp)
            scale=np.linalg.norm(a,axis=0)
            x=np.linalg.solve(a/scale,np.r_[-j,0j,0j])/scale
            back+=(-1)**n*(1 if n==0 else 2)*x[0]
        field.append(-4j*back)
    return np.array(field)

def concentric(key):
    n=int(key[3:])
    angle=-2*np.pi*np.arange(n)/n
    lines=['Title: concentric transmission control']
    for label,prop,radius in [('annulus','3 1 0 1 0',r),('core','5 1 0 1 2',s)]:
        lines+=['Segment: '+label,'properties: '+prop]
        z=radius*np.exp(1j*angle)
        for p,q in zip(z,np.roll(z,-1)):
            lines.append(' '.join('%.16g'%v for v in (p.real,p.imag,q.real,q.imag)))
        lines.append('')
    lines+=['IBCS_Resistances:','','Dielectrics:','1 3.4 -0.08 1 0','2 100 0 1 0','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))),str(trial.G),'meters',1.,1

if __name__=='__main__':
    key,arm=sys.argv[1:]
    path=ROOT/'data'/key
    path.mkdir(exist_ok=True,parents=True)
    if arm=='energy':
        import importlib.util
        sp=importlib.util.spec_from_file_location('energy',ROOT/'enhanced/localfix.py')
        energy=importlib.util.module_from_spec(sp)
        sp.loader.exec_module(energy)
        localfix.install=energy.install
        localfix.summary=energy.summary
    trial.specimen=concentric
    trial.entry(key,arm,0,path,arm+'0')
    x=np.load(path/(arm+'0.npy'),allow_pickle=False)
    print(x[0],series(22),np.max(abs(x/series(22)-1),axis=0),flush=True)
