"""Profile standalone rotation modes against a separately generated GHOST reference."""
import argparse
from pathlib import Path
from time import perf_counter
import numpy as np

from .baseline import fixture
from .metrics import report,score
from fullwave.cyclic import detect_profile,ring_mesh,orbit_map,cyclic_fields
from fullwave.topology import prepare_pec,contacts,norm
from fullwave.boundary import surface_system
from fullwave.direct import Stats
from fullwave.files import frame
from fullwave.materials import C0
from fullwave.symmetry import Symmetry


def test(name,ghz,multiplier,high=False,share=.03,direct=False):
    t,az,el,truth = fixture(name,ghz)
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum()
    h = multiplier*min(.175*C0/(1.e9*ghz),np.sqrt(3.45*area/2600))
    k = 2*np.pi*ghz*1.e9/C0
    stats = Stats()
    start = perf_counter()
    original = prepare_pec(t)
    g = detect_profile(original)
    if g is None:
        raise ValueError('Profile detection failed')
    m = ring_mesh(g,h,.55)
    if len(contacts(m)):
        raise ValueError('Ring mesh has intersections')
    modes = orbit_map(m,g)
    op,elec,mag,_ = surface_system(m,Symmetry(np.zeros(3)),k,'pec',np.zeros(1),share,high)
    stats.record('geometry',start)
    r,pol = frame(az,el)
    out,looks,active = cyclic_fields(m,elec,mag,op,modes,r,pol,None,4,stats,interpolate=not direct)
    f = out[:,[0,1,0,1],[0,1,1,0]]
    extra = {}
    path = f'scratch/ring-{name}-{ghz:g}-{multiplier:g}'
    if direct:
        path += '-direct'
    elif Path(path+'-direct.npy').exists():
        ref = np.load(path+'-direct.npy')
        extra['direct_change'] = float(abs(f-ref).max()/abs(ref).max())
    report('rings',start,name=name,ghz=ghz,multiplier=multiplier,target=h,high=high,share=share,
           dof=op.size,modes=g.count,width=len(modes.rows),active=active,folded=looks,times=stats.seconds,
           residual=stats.residual,pivot=stats.minimum_pivot,angular=stats.angular,native_threads=4,
           cross_asymmetry=float(abs(f[:,2]-f[:,3]).max()/abs(f).max()),
           **extra,**score(f[:,:2],truth))
    np.save(path+'.npy',f)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('ghz',type=float)
    p.add_argument('--spacing',type=float,default=1.)
    p.add_argument('--high',action='store_true')
    p.add_argument('--share',type=float,default=.03)
    p.add_argument('--direct',action='store_true')
    a = p.parse_args()
    test(a.name,a.ghz,a.spacing,a.high,a.share,a.direct)
