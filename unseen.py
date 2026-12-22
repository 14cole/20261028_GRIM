"""Held-out seed test. These materials and asymmetric outlines were frozen after method selection."""
from trial57 import trial,D,main,np
from probe import parse_geometry,build_geometry_snapshot
import sys

def scene(key):
    a,b,phase,f,host,inside={
     'lake':(.122,.073,.82,1.19,'2.62 -.06 1.33 -.02','123 -.15 1 0'),
     'bead':(.073,.107,-.45,.89,'3.32 -.12 1 0','178 -2.6 1.24 -.03'),
     'lobes':(.119,.098,.35,1.41,'3.4 -.08 1.09 0','69 -.1 1 0')
    }[key]
    pts=np.arange(419)*(-2*np.pi/419)
    z=(a*np.cos(pts)+1j*b*np.sin(pts))*(1+.10*np.cos(5*pts+phase)+.045*np.sin(2*pts))
    u=np.arange(339)*(-2*np.pi/339)
    if key=='lake':
        w=(.044*np.cos(u)+.016j*np.sin(u))*(1+.14*np.cos(3*u-.21))+.008+.006j
    elif key=='bead':
        w=(.024*np.cos(u)+.052j*np.sin(u))*np.exp(.29j)+.016-.011j
    else:
        w=(.05*np.cos(u)+.033j*np.sin(u))*(1+.23*np.cos(4*u+.24))-.013+.004j
    rows=['Title: held out '+key]
    for j,(x,law) in enumerate([(z,'3 1 0 1 0'),(w,'5 1 0 1 2')]):
        rows+=['Segment: p%d'%j,'properties: '+law]
        xy=x*np.exp(1j*phase)
        rows+=[' '.join('%.16g'%v for v in (p.real,p.imag,q.real,q.imag)) for p,q in zip(xy,np.roll(xy,-1))]
        rows+=['']
    rows+=['IBCS_Resistances:','','Dielectrics:','1 '+host,'2 '+inside,'']
    return build_geometry_snapshot(*parse_geometry('\n'.join(rows))),str(trial.G),'meters',f,1
if __name__=='__main__':
    trial.specimen=scene
    main(*sys.argv[1:])
