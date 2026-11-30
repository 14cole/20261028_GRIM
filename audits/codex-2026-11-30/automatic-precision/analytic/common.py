"""Shared synthetic cylinder inputs and independent smooth-geometry harmonic fields."""
from pathlib import Path
import numpy as np
from scipy.special import hankel2,h2vp,jv,jvp
C0=299792458.
GHz=3.
RADIUS=.035
CENTER=np.array([.011,-.008])
EPS=3.1-.21j
MU=1.13-.03j
ANG=np.arange(0.,360.,2.)
D=np.array([np.cos(np.deg2rad(ANG)),np.sin(np.deg2rad(ANG))])
K=2*np.pi*GHz*1e9/C0
HERE=Path(__file__).resolve().parent

def vertices(n):
    theta=np.arange(n)*2*np.pi/n
    return CENTER+RADIUS*np.column_stack([np.cos(theta),np.sin(theta)])

def geometry(shape,n,sub=0):
    v=vertices(n)[::-1]
    lines=['Title: Translated synthetic cylinder inscribed regular polygon',f'Segment: boundary {2 if shape=="pec" else 3}',f'properties: 2 {sub} 0 0 0' if shape=='pec' else f'properties: 3 {sub} 0 1 0']
    lines+=[' '.join(format(c,'.17g') for c in [*a,*b]) for a,b in zip(v,np.roll(v,-1,axis=0))]
    return '\n'.join([*lines,'IBCS_Resistances:','','Dielectrics:','1 3.1 -0.21 1.13 -0.03' if shape=='dielectric' else '', ''])

def exact(shape,pol,terms=30):
    n=np.arange(-terms,terms+1)
    z=K*RADIUS
    if shape=='pec':
        b=-jvp(n,z)/h2vp(n,z) if pol=='TE' else -jv(n,z)/hankel2(n,z)
    else:
        refr=np.sqrt(EPS*MU); weighting=refr/(EPS if pol=='TE' else MU)
        h=hankel2(n,z); dh=h2vp(n,z)
        u=jv(n,z*refr); du=jvp(n,z*refr)
        b=(jvp(n,z)*u-weighting*jv(n,z)*du)/(weighting*h*du-dh*u)
    return -4j*np.sum((-1.)**n*b)*np.exp(2j*K*(CENTER@D))

def fields(result):
    return {pol:np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in result['co_solved_samples'][ch]]) for pol,ch in [('TE','VV'),('TM','HH')]}

def error(a,b):return float(np.max(abs(a-b))/np.max(abs(b)))
