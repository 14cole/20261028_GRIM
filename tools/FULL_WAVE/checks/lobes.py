"""Independent CAD targets for rotation without circular meridians."""
import numpy as np
from scipy.spatial.transform import Rotation

from fullwave.alignment import align
from fullwave.boundary import surface_system
from fullwave.cyclic import flux_orbits
from fullwave.solver import Options
from fullwave.symmetry import Symmetry,symmetric_mesh
from fullwave.topology import index,orient,contacts
from fullwave.dihedral import detect,project_group


def blank(n,phase=.38,*,fold=False,flat=False):
    """Tangential fins with two distinct corners per half-tooth."""
    a = phase+np.arange(n)[:,None]*2*np.pi/n+np.array([-.15,.15,.85,1.15])*np.pi/n
    r = np.tile([.063,.063,.038,.038],n)
    p = np.c_[r*np.cos(a.ravel()),r*np.sin(a.ravel()),r*0.]
    t = []
    down = p*[.86,.86,1.]-[0.,0.,.044]
    up = p+[0.,0.,.025]
    for j in range(len(p)):
        t.append([[0.,0.,.025],up[j-1],up[j]])
        if flat:
            continue
        t.append([[0.,0.,-.044],down[j],down[j-1]])
        q = [down[j-1],down[j],up[j],up[j-1]]
        if fold and j%2:
            q = q[1:]+q[:1]
        t += [[q[0],q[1],q[2]],[q[0],q[2],q[3]]]
    return np.array(t)+[.09,.021,-.04]


def geometry(n,flat=False):
    original = blank(n,fold=True,flat=flat)
    return original@Rotation.from_rotvec([.35,-.74,.412]).as_matrix().T


def part(n,h=.036,*,flat=False,cancel=None,restore=True):
    t,local = align(geometry(n,flat),Options())
    m = index(t)
    orient(m,allow_open=flat)
    wedge = detect(m,cancel)
    if wedge is None or wedge.count!=n:
        raise ValueError('Rotational order not recovered')
    piece = symmetric_mesh(m,wedge,h,grading=.82,cancel=cancel)
    if restore:
        piece = project_group(piece,wedge,cancel)
    orient(piece,allow_open=flat)
    if len(contacts(piece,cancel)):
        raise ValueError('Sector replication introduced a self-intersection')
    return piece,wedge,local


def build(n,k,kind='pec',h=.036,*,cancel=None,restore=True):
    m,p,local = part(n,h,flat=kind=='sheet',cancel=cancel,restore=restore)
    law = dict(pec=0j,loaded=81.+44j,sheet=37.-12j)
    op,j,u,_ = surface_system(m,Symmetry(np.zeros(3)),k,kind,np.array([law[kind]]),.03,False)
    modes = flux_orbits(m,p,op)
    return m,p,op,j,u,modes
