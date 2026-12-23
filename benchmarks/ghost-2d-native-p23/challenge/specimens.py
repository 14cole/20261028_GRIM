"""Two unseen broadband fixtures and the independent review's skewed-core probes."""
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry

def extra_case(g,key):
    text=['Title: '+key]
    def add(tag,n,flags,points):
        text.extend(['Segment: loop'+str(len(text)),f'properties: {tag} {n} {flags}'])
        for a,b in zip(points,points[1:]+points[:1]):
            text.append(' '.join('%.16g'%c for c in (*a,*b)))
        text.append('')
    def body(cx,cy,r,ratio,theta,n,d,f):
        a=-2*np.pi*np.arange(n)/n
        rho=r*(1+d*np.cos(3*a+f)+.061*np.sin(2*a+1.9)+.032*np.sin(5*a-.4))
        z=(np.cos(a)+1j*ratio*np.sin(a))*rho*np.exp(1j*theta)+cx+1j*cy
        return list(zip(z.real,z.imag))
    ibc=[]
    if key=='duet':
        # Unequal lossy and magnetic scatterers. No reflected half or common axis.
        add(3,-20,'0 1 0',body(-.330,-.087,.268,.78,.32,39,.124,.7))
        add(3,-20,'0 2 0',body(.219,.127,.174,1.16,-.53,33,.107,-1.1))
        mats=['1 4.2 -.14 1 0','2 3.9 -.39 1.48 -.08']
    elif key=='mantle':
        # Slanted asymmetric lossy coating with an offset impedance backing.
        add(3,-20,'0 1 0',body(.006,.01,.304,.85,-.25,47,.138,-.21))
        add(4,-20,'9 1 0',body(.032,.006,.165,.84,.66,31,.111,.43))
        ibc=['9 constant 63 -15 0 0']
        mats=['1 5.7 -.61 1.21 -.04']
    elif key in ('skew400','pecnear'):
        # Geometry parameters from the G2D-0064 independent report at 44b884d9.
        turn,ph=np.random.default_rng(39013).uniform(-np.pi,np.pi,size=2)
        t=np.asarray(-2*np.pi*np.arange(500)/500,complex)
        for tag,mat,a,b,phi,n,w,x,y in [(3,'0 5 0',.137,.098,0.,5,.053,0.,0.),
                                     (5,'0 5 4',.049,.028,.71+ph,4,.12,.019,-.012)]:
            r=1+w*(np.cos(n*t+ph)+.38*np.sin(3*t-.6))
            u=a*r*np.cos(t)
            v=b*r*np.sin(t)
            z=((u+1j*v)*np.exp(1j*phi)+x+1j*y)*np.exp(1j*turn)
            add(tag,1,mat,list(zip(z.real,z.imag)))
        if key=='pecnear':
            add(2,60,'0 0 0',[(.19,-.03),(.19,.04),(.23,.05),(.24,-.02)])
        mats=['4 400 0 1 0','5 3.07 -0.063 1 0']
    else:
        raise KeyError(key)
    geometry='\n'.join(text+['IBCS_Resistances:']+ibc+['','Dielectrics:']+mats+[''])
    return build_geometry_snapshot(*parse_geometry(geometry)),str(g),'meters',.9,1
