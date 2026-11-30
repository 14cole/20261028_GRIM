"""Smooth ellipse and literal inscribed controls (meters, exp(+iωt))."""
import numpy as np
CENTER=np.array([.011,-.007])
AXES=np.array([.027,.0145])
ANGLE=.43
Q=np.array([[np.cos(ANGLE),-np.sin(ANGLE)],[np.sin(ANGLE),np.cos(ANGLE)]])
EPS=2.8-.18j
MU=1.21-.025j
FREQ=5.
def ellipse_points(count,offset,axes=AXES):
    t=2*np.pi*(np.arange(count)+offset)/count
    directions=np.column_stack((np.cos(t),np.sin(t)))
    xy=CENTER+(directions*axes)@Q.T
    normal=(directions/axes)@Q.T
    return xy,normal/np.linalg.norm(normal,axis=1)[:,None]
def vertices(count,axes=AXES): return ellipse_points(count,0,axes)[0]
def configuration(name):
    from holdout_cases import CASES
    key=name.split('-')[0]
    if key in CASES: return CASES[key][0], np.array(CASES[key][1])
    if name.startswith("slender15"): return 15., np.array([.042,.007])
    return (15. if name.startswith("ellipse15") else FREQ),AXES
def geo(count, panels=1,axes=AXES,eps=EPS,mu=MU):
    v=vertices(count,axes)[::-1]
    lines=['Title: rotated and translated lossy dielectric ellipse inscribed polygon',
           'Segment: dielectric','properties: 3 %d 0 1 0'%panels]
    lines.extend(' '.join(format(a,'.17g') for a in [*p,*r]) for p,r in zip(v,np.roll(v,-1,axis=0)))
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',f'1 {eps.real} {eps.imag} {mu.real} {mu.imag}',''])
