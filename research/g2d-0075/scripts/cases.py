"""Withheld cases for G2D-0079. A cylinder case is one description that yields both the polygon GHOST meshes and the exact series."""
import numpy as np
C0=299792458.
def polygon(b,m):
    """Clockwise polygon with the circle's area and a deliberately odd starting angle."""
    r=b['a']*np.sqrt((2*np.pi/m)/np.sin(2*np.pi/m));t=.3137+7.1*b['a']-2*np.pi*np.arange(m)/m
    return np.column_stack((b['c'][0]+r*np.cos(t),b['c'][1]+r*np.sin(t)))
def text(title,loops,materials,ibcs,opened=False):
    out=['Title: '+title]
    for i,(p,prop) in enumerate(loops):
        out+=['Segment: "part %d" %s'%(i,prop.split()[0]),'properties: '+prop]+['%.15g %.15g %.15g %.15g'%(*a,*b) for a,b in (zip(p[:-1],p[1:]) if opened else zip(p,np.roll(p,-1,axis=0)))]
    out+=['','IBCS_Resistances:']+['%d constant %.15g %.15g %.15g %.15g'%(f,z.real,z.imag,z.real,z.imag) for f,z in ibcs]+['','Dielectrics:']+['%d %.15g %.15g %.15g %.15g'%(f,e.real,e.imag,m.real,m.imag) for f,e,m in materials]
    return '\n'.join(out)+'\n'
def cylinders(bodies,ghz,density,panels=None):
    """(loops, materials, ibcs). Panels per shortest adjoining wavelength = density; one panel per chord."""
    k0=2*np.pi*ghz*1e9/C0;loops,mats,ibcs=[],[],[]
    def visit(b,outer,flag):
        n0=abs(np.sqrt(complex(outer[0])*complex(outer[1])));kind=b.get('kind')
        own=0 if kind else abs(np.sqrt(complex(b['eps'])*complex(b.get('mu',1.))))
        m=max(24,int(np.ceil(b.get('refine',1.)*density*k0*max(n0,own)*b['a'])))
        if panels:m=int(panels*b.get('share',1.))
        z=0
        if kind=='ibc':ibcs.append((50+len(ibcs),complex(b['zs'])));z=ibcs[-1][0]
        if kind:loops.append((polygon(b,m),'%d 1 %d %d 0'%(4 if flag else 2,z,flag)));return
        mats.append((len(mats)+1,complex(b['eps']),complex(b.get('mu',1.))));mine=mats[-1][0]
        loops.append((polygon(b,m),'5 1 0 %d %d'%(flag,mine) if flag else '3 1 0 %d 0'%mine))
        for c in b.get('inside') or []:visit(c,(b['eps'],b.get('mu',1.)),mine)
    for b in bodies:visit(b,(1.,1.),0)
    return loops,mats,ibcs
def snapshot(title,loops,mats,ibcs,opened=False):
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    return build_geometry_snapshot(*parse_geometry(text(title,loops,mats,ibcs,opened)))
