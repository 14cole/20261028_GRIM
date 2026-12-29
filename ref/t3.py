"""Generate blind T3 inputs/expectations with standard EM formulae. Run at review root."""
import numpy as np, mpmath as mp, json
from scipy.optimize import root
from pathlib import Path
C=299792458
Z0=376.730313668
def mref(f,layers):
    mp.mp.dps=85
    M=mp.eye(2)
    for d,e,m in layers:
        if d==0: A=mp.matrix([[1,0],[mp.mpf(Z0)/e,1]])
        else:
            z=mp.sqrt(mp.mpc(m)/e)
            k=2*mp.pi*mp.mpf(f)*10**9/C*mp.mpf(254)/10000*d*mp.sqrt(mp.mpc(e)*m)
            a,b=mp.cos(k),mp.j*mp.sin(k)
            A=mp.matrix([[a,z*b],[b/z,a]])
        M=M*A
    return complex((M[0,1]-M[1,1])/(M[0,1]+M[1,1]))
def refl(f,layers):
    r=-np.ones_like(f,dtype=complex)
    for d,e,m in layers[::-1]:
        if d==0:
            y=Z0/e
            r=(2*r-y*(1+r))/(2+y*(1+r))
        else:
            z=np.sqrt(m/e+0j)
            b=(1-z)/(1+z)
            a=(r+b)/(1+b*r)*np.exp(-4j*np.pi*f*1e9/C*.0254*d*np.sqrt(e*m+0j))
            r=(a-b)/(1-b*a)
    return r
def save():
    datum={'thresholds':'Gamma 1e-6; interpolation 0.01; search 0.1 dB. No silent incorrect phase branch. No definite causal rejection of exact causal model.', 'format':'inches GHz, (d,e,m), d=0 means sheet R=e. Complex strings use +jwt.','rows':{},'cancel':{},'phase':{},'kk':{},'mix':{}}
    F=C/.0254/8/1e9
    for tag,lo,hi,L in [
            ('slab',2.,32.,[(.51,4-.025j,1)]),
            ('sheet',3.,19.,[(0,498,1),(.37,2.5-.001j,1),(0,768,1),(.638,1,1)]),
            ('period',F,F*33,[(1.,4,1)]),
            ('kink',2.,22.,[(.42,3-.06j,1)]),
            ('mirror',F*.9,F*1.1,[(.5,16,1),(2.,1,1)]*4+[(2.,1-.000005j,1)]),
            ('comb',1.,55.,[(.064,9-.03j,1),(.231,1.8-.001j,1)]*10)]:
        f=np.linspace(lo,hi,50001)
        if tag=='kink':
            table=[[2,3],[8.057,3],[8.0574,13],[8.058,3],[22,3]]
            f=np.unique(np.r_[f,np.linspace(8.057,8.058,2001)])
            L2=[(.42,np.interp(f,*np.array(table).T)-.06j,1)]
        else: L2=L
        r=refl(f,L2)
        for i in (3,9127,43004):
            A=L if tag!='kink' else [(.42,L2[0][1][i],1)]
            assert abs(r[i]-mref(float(f[i]),A))<1e-7
        datum['rows'][tag]=[lo,hi,L,table if tag=='kink' else None]
        np.savez_compressed('cases/t3_'+tag+'.npz',f=f[::100],r=r[::100])
        np.savez_compressed('out/t3_dense'+tag+'.npz',f=f,r=r)
    for N in range(3,19):
        A=[(.5,16,1),(2.,1,1)]
        for j in range(2):
            B=A[::(-1 if j else 1)]
            L=B*N+B[::-1]*N+[(1.,1,1)]
            r=mref(F,L)
            datum['cancel'][str(N)+'_'+str(j)]=[F,L,r]
    for i in (4,14,24,32):
        L=[(.5,16,1),(2.,1,1)]*i
        datum['cancel']['plain'+str(i)]=[F,L,mref(F,L)]
    for tag,d,lo,hi,n,e,m,gap,noise in [
            ('resonant',.26,.08,18,600,None,1.3-.09j,0,0),
            ('loss',.7,.3,19,255,9.-3.j,1.-.6j,0,0),
            ('thick',2.,3.5,15,301,4.5-.007j,1.,0,0),
            ('sparse',1.25,1.,21.,19,10.-.4j,1.1-.09j,0,0),
            ('gap',.26,2.,13,251,5.-.24j,1.08-.07j,.031,0),
            ('noise',.46,.6,16.,501,6.-.3j,1.1-.02j,0,1e-4),
            ('clean',.265,.05,20,605,5.-.12j,1.,0,0)]:
        f=np.linspace(lo,hi,n)
        if e==None:e=2+4/(1-(f/7.13)**2+1j*f/7.13*.025)
        eta=np.sqrt(m/e+0j)
        b=(eta-1)/(eta+1)
        k=2*np.pi*f*1e9/C*.0254
        p=np.exp(-1j*k*d*np.sqrt(e*m))
        s11=b*(1-p*p)/(1-b*b*p*p)
        s21=p*(1-b*b)/(1-b*b*p*p)
        assert np.max(abs((1-s11**2+s21**2)/(2*s21)-np.cos(k*d*np.sqrt(e*m)))/(1+abs(1/p)))<1e-10
        rng=np.random.default_rng(527987)
        a=lambda q:q*np.exp(-2j*k*gap)+noise*(rng.normal(size=n)+1j*rng.normal(size=n))
        np.savez('cases/t3_phase'+tag+'.npz',f=f,s11=a(s11),s21=a(s21),e=e+0*f,m=m+0*f)
        datum['phase'][tag]=dict(d=d,gap=gap,noise=noise)
    for tag,n,lo,hi,noise in [('wide',801,.0001,1e5,0),('cut',111,6.,12.,0),('coarse',11,.01,1e3,0),('noisy',151,.1,300,.01),('reversed',801,.0001,1e5,0)]:
        f=np.geomspace(lo,hi,n)
        e=1+8/(1+1j*f/8.)
        if tag=='reversed':e=e.real[::-1]+1j*e.imag
        e=e+np.random.default_rng(12617).normal(size=n)*noise
        np.savez('cases/t3_kk'+tag+'.npz',f=f,e=e)
        datum['kk'][tag]='anti-Debye slope (inconsistent)' if tag=='reversed' else 'Debye + noise' if noise else 'causal Debye'
    for i in range(3,6):
        # enforce linear permittivity mixing and a known perfect match
        f=9.7; d=.108
        def residual(q):
            r=refl(f,[(d,complex(*q),1)])
            return [r.real,r.imag]
        sol=root(residual,[8,-4],tol=1e-12)
        E=complex(*sol.x)
        assert E.imag<0 and abs(mref(f,[(d,E,1)]))<1e-10
        weights={3:[.339,.178,.483],4:[.109,.284,.17,.437],5:[.21,.14,.085,.102,.463]}[i]
        vals=[2-.05j,24-.3j,5-3j,12-.15j][:i-1]
        vals+=[(E-sum(v*w for v,w in zip(vals,weights)))/weights[-1]]
        assert vals[-1].imag<0 and vals[-1].real>0
        datum['mix'][i]=[f,d,weights,vals,E,'linear mixture perfect match Gamma=0, target -50 dB feasible']
    Path('cases/t3.json').write_text(json.dumps(datum,default=str,indent=1))
if __name__=='__main__':save()
