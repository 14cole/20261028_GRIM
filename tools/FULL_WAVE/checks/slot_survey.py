"""Can projected normals identify broad facing surfaces on coarse CAD and solver grids?"""
from argparse import ArgumentParser
from itertools import product
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from fullwave import solve,solver
from fullwave.proximity import facing
from fullwave.topology import norm,check
from orchestration.checks.full_wave import bodies
from . import groove
from .metrics import report


def sample(mesh,sign,h,k,cancel):
    """Pilot. Discard nonelectrical, tiny and isolated patches."""
    check(cancel)
    f = np.concatenate([mesh.faces[sign>0],mesh.faces[sign<0,::-1]])
    if not len(f):
        return None
    t = mesh.points[f]
    cross = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    twice = norm(cross)
    n = cross/twice[:,None]
    center = t.mean(1)
    q,j = facing(t,center,n,.5*h,cancel)
    sep = q-center
    gap = norm(sep)
    keep = ((j>=0)&(gap>2.e-9*mesh.size)&(np.sum(n*sep,axis=1)>.98*gap)
            &(np.sum(n*n[j],axis=1)<-.98))
    if not keep.any():
        return None
    check(cancel)
    # Group triangles connected through vertices. Avoid combining many
    # spatially isolated samples into one electrically large area.
    touched,ids = np.unique(f[keep],return_inverse=True)
    ids = ids.reshape(-1,3)
    links = coo_matrix((np.ones(2*len(ids),bool),
                        (np.repeat(ids[:,0],2),ids[:,1:].ravel())),shape=(len(touched),)*2)
    count,labels = connected_components(links,directed=False)
    group = labels[ids[:,0]]
    area = .5*np.bincount(group,twice[keep])
    scale = np.sqrt(area)
    upper = np.zeros(count)
    np.maximum.at(upper,group,gap[keep])
    merit = scale/np.maximum(4*upper,.1*2*np.pi/k)
    index = int(merit.argmax())
    check(cancel)
    return dict(samples=int(keep.sum()),groups=int(count),minimum_m=float(gap[keep].min()),
                fraction_h=float(gap[keep].min()/h),largest_merit=float(merit[index]),
                area_m2=float(area[index]),width_m=float(upper[index]),
                wavelengths=float(scale[index]*k/(2*np.pi)),warn=bool(merit[index]>=1.))


EXTRA = ['flat','thin','notch','open','split','close','sphere','outside','wire','fin','duct','rocket']


def data(tag,width):
    if tag=='annulus':
        pts = groove.profile(width)
        r = (.035+width*.0005)
        ref = 2*r*groove.SIDES*np.sin(np.pi/groove.SIDES)*.06
        return bodies.turned(pts,groove.SIDES)[:,:,[0,2,1]]*[1.,-1.,1.],ref if width else 0.
    def box(*q):
        return bodies.box(np.array(q[:3],float)*.001,np.array(q[3:],float)*.001)
    slab = box(-55,-55,0,55,55,10)
    if tag=='flat':
        return slab,0.
    if tag=='thin':
        return box(-55,-55,0,55,55,.2),0.
    if tag=='notch':
        from .nonmatching import build
        t,_,_ = build('notch','mixed',209)
        return t,.108*.054
    if tag=='open':
        return np.concatenate([slab,box(-55,-55,12,55,55,22)]),.11**2
    if tag=='split':
        return np.concatenate([slab,box(-17,-17,12,17,17,25)]),.034**2
    if tag=='close':
        from .gaps import geometry,model
        return geometry(model('pec',.00025)[0],'ico'),None
    if tag=='sphere':
        return bodies.ball_mesh(.05,2),0.
    if tag=='outside':
        return np.concatenate([slab,box(-55,-55,30,55,55,40)]),0.
    if tag=='wire':
        return np.concatenate([slab,box(-55,-1,11,55,1,22)]),.11*.002
    if tag=='rocket':
        from .baseline import fixture
        return fixture('rocket',3.)[0],None
    from .rim_cases import profile
    return bodies.turned(profile(tag),80)[:,:,[0,2,1]]*[1.,-1.,1.],None


def run(name,width,method):
    t,area = data(name,width)
    ghz = 3. if name=='rocket' else 1.2
    opt = dict(threads=1)
    if method=='dense':
        opt.update(algorithm='dense',minimum=1600)
    original = solver._preflight
    measured = dict(name=name,mm=width,ghz=ghz,method=method,area=area)
    def capture(scene,*args,**kwargs):
        p = original(scene,*args,**kwargs)
        measured.update(dof=p.diagnostics['dof'],spacing=p.spacing,
                        flags=p.alerts,algorithm=p.diagnostics['algorithm'])
        for grid,mesh in [('input',scene.mesh),('final',p.mesh)]:
            tic = perf_counter()
            check = sample(mesh,solver._exterior_sign(scene,mesh),p.spacing,p.k,None)
            elapsed = perf_counter()-tic
            if check and area:
                check.update(area_error=abs(check['area_m2']/area-1))
            measured[grid] = dict(check=check,seconds=elapsed,faces=len(mesh.faces))
        return p
    start = perf_counter()
    try:
        with patch.object(solver,'_preflight',capture):
            solve(t,[ghz],[0.],[0.],options=opt,plan=True,progress=None)
    except ValueError as e:
        return report('refused',start,reason=str(e),**measured)
    report('slot_scan',start,**measured)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--names',nargs='+',default=['annulus',*EXTRA])
    args = p.parse_args()
    for name in args.names:
        widths = groove.WIDTHS if name=='annulus' else [0.]
        for g,q in product(widths,['auto','dense'] if name=='annulus' else ['auto']):
            run(name,g,q)
