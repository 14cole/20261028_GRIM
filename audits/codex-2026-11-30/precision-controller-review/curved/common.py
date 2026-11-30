"""Literal withheld fixture geometries and field conventions."""
from pathlib import Path
import numpy as np
from scipy.special import hankel2,h2vp,jv,jvp
from scipy.spatial.distance import pdist
ROOT=Path(__file__).resolve().parent
FREQ={'circle':3.6,'pear':4.4,'smooth':2.7}
N={'circle':49,'pear':79,'smooth':263}
CENTER={'circle':np.array([-.0127,.0183]),'pear':np.array([.023,-.015]),'smooth':np.array([.0074,.0109])}
EPS,MU=2.27-.11j,1.07-.025j
C0=299792458.; RADIUS=.0445
ANG=np.arange(0.,360.,2.);D=np.array([np.cos(np.deg2rad(ANG)),np.sin(np.deg2rad(ANG))])

def vertices(shape,mult=1):
    t=np.arange(N[shape]*mult)*2*np.pi/(N[shape]*mult)
    if shape=='circle':
        theta=t+.23*np.sin(t+.22)+.08*np.sin(2*t-.47)
        v=RADIUS*np.column_stack((np.cos(theta),np.sin(theta)))
    elif shape=='smooth':
        a=(2*np.pi)/(N[shape]*mult); radius=.0297*np.sqrt(a/np.sin(a)); v=radius*np.column_stack([np.cos(t),np.sin(t)])
    else:
        v=np.column_stack((.132*np.cos(t)+.009*np.cos(2*t),.038*np.sin(t)*(1+.24*np.cos(t))+.003*np.sin(2*t+.3)))
        phi=.31; c,s=np.cos(phi),np.sin(phi);v=v@np.array([[c,s],[-s,c]])
    return CENTER[shape]+v

def geometry(shape,sub=0,mult=1):
    v=vertices(shape,mult)[::-1];typ=3 if shape=='circle' else 2
    lines=[f'Title: withheld {shape}',f'Segment: boundary {typ}',f'properties: {typ} {sub} 0 {1 if typ==3 else 0} 0']
    lines+=[' '.join(format(x,'.17g') for x in [*a,*b]) for a,b in zip(v,np.roll(v,-1,axis=0))]
    lines+=['IBCS_Resistances:','','Dielectrics:']
    if typ==3:lines+=['1 2.27 -0.11 1.07 -0.025']
    return '\n'.join(lines)+'\n'

def exact(pol,terms=42):
    k=2*np.pi*FREQ['circle']*1e9/C0; z=k*RADIUS;n=np.arange(-terms,terms+1); refr=np.sqrt(EPS*MU); w=refr/(EPS if pol=='TE' else MU)
    h=hankel2(n,z); dh=h2vp(n,z); u=jv(n,z*refr);du=jvp(n,z*refr)
    b=(jvp(n,z)*u-w*jv(n,z)*du)/(w*h*du-dh*u)
    return -4j*np.sum((-1.)**n*b)*np.exp(2j*k*(CENTER['circle']@D))

def error(a,b):return float(np.max(abs(a-b))/np.max(abs(b)))

def fields(r):
    return {p:np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in r['co_solved_samples'][ch]]) for p,ch in [('TE','VV'),('TM','HH')]}


def exact_pec_circle(pol,terms=36):
    k=2*np.pi*FREQ['smooth']*1e9/C0; z=k*.0297; n=np.arange(-terms,terms+1)
    coeff=-jvp(n,z)/h2vp(n,z) if pol=='TE' else -jv(n,z)/hankel2(n,z)
    return -4j*np.sum((-1.)**n*coeff)*np.exp(2j*k*(CENTER['smooth']@D))
