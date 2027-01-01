"""Schur coupling of surface currents to FFT volume polarizations.

Normalize H by eta0. All terms use SI distances and the same complex
bilinear reaction as the surface solver. Keep the conductor solve linear
in the volume source so it can appear inside a Krylov matrix product.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from time import perf_counter

import numpy as np
from scipy.linalg import solve_triangular
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

from .assembly import fluxes, Operator, waves
from .blocked import thin_qr
from .interior import field_matrix, locations
from .native import project
from .regions import incidence_sign
from .remesh import fit_surface
from .symmetry import Symmetry, detect, symmetric_mesh
from .topology import check, contacts, norm, normals, orient, prepare_pec


@dataclass
class Skin:
    mesh: object
    current: object
    spacing: float
    k: float
    order: int = 2
    magnetic: object = None
    operator: object = None
    closed: np.ndarray | None = None
    sided: np.ndarray | None = None
    law: dict | None = None

    def plan(self,maximum,magnetic,lights,opts):
        n = self.current.shape[1]
        size = maximum*(6 if magnetic else 3)
        checks = 3*(12+opts.interior_points)
        # Retain the tested boundary matrix and thin QR, both coupling
        # operators (one explicitly, the reverse as a signed transpose),
        # and near-field quadrature and initialization workspaces.
        memory = 16*(5*n*(n+checks)+size*(n+checks)+min(maximum,1024)*6*n)+100_000_000
        if self.closed is not None and not self.closed.all():
            # Worst case for paired samples on an oblique sheet. Allow
            # extra room for the contiguous quadrature buffers.
            memory += maximum*max(2,self.order)**3*192
        fixed = n*n*5e-7+n**3*4.e-10+size*n*4.e-8*(1.+.18*self.order**3)
        per_wave = (size*n+n*n)*2.*16/12.e9
        seconds = fixed*4/min(4,opts.threads)+2*lights*24*per_wave
        return int(memory),float(seconds)


def skin(mesh,pairs,k,opts,cancel,cell=None,*,specs=None,root=None,ghz=None):
    if opts.algorithm not in ('auto','dense') or opts.scratch_dir is not None:
        raise ValueError("Volume coupling to metal uses a dense in-memory conductor factor")
    if specs is not None and any('sheet' in s or 'impedance' in s for s in specs):
        from .sheet_cells import build
        return build(mesh,specs,k,ghz,root,opts,cancel,cell)
    sign = np.array([incidence_sign(pair,'pec') for pair in pairs])[mesh.block]
    t = mesh.triangles
    surface = np.concatenate([t[sign<0],t[sign>0,::-1]])
    source = prepare_pec(surface,weld=opts.weld_m,cancel=cancel,join=False)
    if len(source.faces)!=len(surface):
        raise ValueError("A volume inside a closed PEC enclosure is not an exterior scattering domain")
    area = .5*norm(np.cross(surface[:,1]-surface[:,0],surface[:,2]-surface[:,0])).sum()
    spacing,grade,minimum = opts.settings()
    h = min(2*np.pi*spacing/k,np.sqrt(3.45*area/minimum))
    order = 2
    if cell is not None and any('pec' in pair and 'air' not in pair for pair in pairs):
        # Coupling samples charge on the scale of each intersecting
        # cube. Enforce a target no longer than its half diagonal.
        h = min(h,.5*np.sqrt(3.)*cell)
        order = max(2,int(np.ceil(cell/h)))
        if order>4:
            raise ValueError("The volume cells are too large relative to the conductor mesh. "
                             "Increase volume_cells or use homogeneous transmission surfaces")
    if 3.45*area/h**2>450000:
        raise ValueError("The volume-coupled conductor would exceed the surface mesh limit")
    if k*source.size<.001 or k*h<.001:
        raise ValueError("Conductor is too small electrically for the coupled current basis")
    group = detect(source,cancel=cancel) if opts.symmetry else Symmetry(np.zeros(3))
    clear = None
    if opts.gap_refine:
        from .proximity import discover
        clear = discover(source,np.ones(len(source.faces),np.int8),h,cancel,
                         sag=.01 if opts.quality=='fine' else .0225)
    m = symmetric_mesh(source,group,h,grading=grade,cancel=cancel,max_faces=300000,clearance=clear)
    if opts.fit:
        m = fit_surface(m,source,group,h,cancel,clear)
    orient(m)
    if len(contacts(m,cancel)):
        raise ValueError("Remeshed coupled conductor intersects itself. Reduce surface spacing")
    return Skin(m,fluxes(m)[0],h,k,order)


def _wall_distance(t,x,q,i,outer,tolerance,cancel):
    """Signed distance from points to a closed, outward-oriented wall.

    Projection returns just one face. At an edge or corner it can be
    tangent to the point displacement, or even give the opposite sign.
    Resolve non-normal projections by winding, after a cheap box test.
    Signs within the caller's exclusion distance do not affect its mask.
    """
    from .topology import winding
    v = x-q
    distance = norm(v)
    component = np.einsum('ni,ni->n',v,outer[i])
    signed = np.copysign(distance,component)
    ids = np.flatnonzero((distance>=tolerance)&(abs(component)<(1.-1.e-10)*distance))
    if len(ids):
        low,high = t.min((0,1)),t.max((0,1))
        outside = np.any((x[ids]<low)|(x[ids]>high),axis=1)
        signed[ids] = distance[ids]
        ids = ids[~outside]
        batch = max(1,100000//len(t))
        for j in range(0,len(ids),batch):
            check(cancel)
            k = ids[j:j+batch]
            number = winding(t,x[k])
            if not np.all(np.minimum(abs(number),abs(number-1.))<1.e-4):
                raise ValueError("Cannot classify the bulk cells beside a metal edge. "
                                 "Check the closed surface or refine the mesh")
            signed[k[number>.5]] *= -1.
    return signed


def _taps(t,points,d,order=2,cancel=None):
    """Average off-surface fields on the exterior part of cells cut by metal."""
    closest,index = project(t,points)
    outer = normals(t)
    distance = _wall_distance(t,points,closest,index,outer,.88*d,cancel)
    if np.any(distance<-.95*d):
        raise ValueError("Bulk cells appear inside metal. Check the conductor surface location and nesting")
    near = distance<.88*d
    far = np.flatnonzero(~near)
    if not near.any():
        return points,far,np.ones(len(points)),0,0
    g,w = np.polynomial.legendre.leggauss(order)
    idx = np.array(list(product(range(order),repeat=3)))
    shifts = g[idx]*(d/2)
    ids = np.flatnonzero(near)
    x = (points[ids,None]+shifts).reshape(-1,3)
    y,tri = project(t,x)
    side = _wall_distance(t,x,y,tri,outer,1.e-6*d,cancel)
    ok = (side>1.e-6*d).reshape(len(ids),-1)
    measure = ok*np.prod(w[idx],axis=1)[None]
    hits = measure.sum(axis=-1)
    # A sliver of dielectric can occupy less than the closest Gauss
    # point. Use an exterior point close to the actual flux support.
    empty = ids[hits==0]
    patch = closest[empty]+.04*d*outer[index[empty]]
    if len(empty):
        q,j = project(t,patch)
        if np.any(_wall_distance(t,patch,q,j,outer,1.e-6*d,cancel)<1.e-6*d):
            raise ValueError("Volume cell straddles closely spaced PEC walls. Refine the volume grid")
    i,j = np.nonzero(ok)
    taps = np.concatenate([points[far],x[i*len(shifts)+j],patch])
    owners = np.r_[far,ids[i],empty]
    weights = np.r_[np.ones(len(far)),measure[i,j]/hits[i],np.ones(len(empty))]
    return taps,owners,weights,len(ids),len(empty)


def coupling(s,points,d,count,threads,cancel,taps):
    """C maps surface J to the three or six fields in each volume cell."""
    n = s.current.shape[1]
    out = np.zeros((len(points),count,n),complex)
    taps,owners,weights,near,patch = taps
    zero = csr_matrix(s.current.shape)
    maps = [(s.current,s.magnetic)]
    if count==6:
        # The electric field from -M has the same integral as eta0 H
        # from J. The duality sign is essential for magnetic loads.
        # In the dual problem (J,M) becomes (M,-J).
        maps.append((zero if s.magnetic is None else s.magnetic,-s.current))
    limit = min(1024,max(16,2_000_000//(3*n)))
    for block,(e,m) in enumerate(maps):
        for start in range(0,len(taps),limit):
            check(cancel)
            sl = slice(start,start+limit)
            value = field_matrix(s.mesh,e,m,s.k,taps[sl],threads,cancel).reshape(-1,3,n)
            rows = owners[sl]
            dst = out[:,block*3:block*3+3]
            if np.all(weights[sl]==1.):
                dst[rows] = value
            else:
                value *= weights[sl,None,None]
                # Repeated owners are adjacent. Avoid a slow scalar
                # np.add.at on the entire dense transfer matrix.
                first = np.r_[0,np.flatnonzero(rows[1:]!=rows[:-1])+1]
                dst[rows[first]] += np.add.reduceat(value,first,axis=0)
            del value
    return out.reshape(-1,n),dict(cut_cells=near,sliver_samples=patch,surface_samples=len(taps))


def _probe_volume(x,points,d,k,count,cancel,taps):
    from .volume import _dynamic
    # Use the same exterior dipole locations and weights as the wall
    # load. Mixing a cuboid control source with an exterior-only load
    # would give the two equations different fields near metal.
    xyz,owners,weights,_,_ = taps
    out = np.zeros((len(x),3,len(points),count),complex)
    for i,site in enumerate(x):
        check(cancel)
        for start in range(0,len(xyz),32768):
            sl = slice(start,start+32768)
            a,c = _dynamic((site-xyz[sl])/d,k*d)
            p = owners[sl]
            first = np.r_[0,np.flatnonzero(p[1:]!=p[:-1])+1]
            to = p[first]
            a = np.add.reduceat(a*weights[sl,None,None],first,axis=0)
            block = out[i].transpose(1,0,2)
            block[to,:,:3] += a
            if count==6:
                c = np.add.reduceat(c*weights[sl,None],first,axis=0)
                for u in range(3):
                    j,l = (u+1)%3,(u+2)%3
                    block[to,u,3+j] -= c[:,l]
                    block[to,u,3+l] += c[:,j]
    return out.reshape(len(x)*3,len(points)*count)


class Coupled:
    """Eliminate the conductor by a tall, CHIEF-stabilized QR factorization."""
    def __init__(self,s,points,d,count,opts,info,cancel):
        self.s,self.d,self.count,self.opts = s,d,count,opts
        self.cancel,self.info = cancel,info
        self.n = n = s.current.shape[1]
        tic = perf_counter()
        op = s.operator or Operator(s.mesh,s.current,s.k,high=opts.quality=='fine')
        # The surface law contributes a separate symmetric local matrix.
        # Apply integral controls to the nonlocal part alone.
        integral = op if s.operator is None else op.ops[0]
        integral.reciprocal()
        if opts.near_tolerance is not None:
            integral.control_near(opts.near_tolerance)
        z = op.submatrix(np.arange(n),threads=opts.threads,cancel=cancel)
        if opts.near_tolerance is not None:
            info['near_integrals'] = integral.near_report()
            if info['near_integrals']['unresolved']:
                info['alerts'].append("Coupled conductor near integrals missed the tolerance")
        # Probe only where the volume quadrature can be tested away
        # from its singular cells. Reserve independent points.
        proposed = max(32,2*(12+opts.interior_points))
        solid = s.mesh.triangles
        if s.closed is not None and not s.closed.all():
            from .sheet_cells import average
            taps = average(s,points,d,cancel)
            solid = solid[s.closed]
        else:
            taps = _taps(solid,points,d,s.order,cancel)
        x = np.empty((0,3))
        if len(solid):
            x,clearance = locations(solid,max(d,s.spacing),proposed,cancel)
        if len(x):
            good = cKDTree(points).query(x)[0]>1.1*d
            if np.count_nonzero(good)<(8 if opts.interior_points else 4):
                # A shifted grid can put centers of cut cells deep
                # inside a small conductor. The kernel in _probe_volume
                # uses exclusively exterior dipoles, so screen those
                # actual positions and the wall itself in that case.
                good = (clearance>.2*d)&(cKDTree(taps[0]).query(x)[0]>.5*d)
            x = x[good][:12+opts.interior_points]
        self.fit = min(12,len(x)//2 if opts.interior_points else len(x))
        if len(solid) and self.fit<4:
            raise ValueError("Too little resolved metal interior for the coupled field check. "
                             "Increase volume_cells or use homogeneous transmission surfaces")
        self.x = x = x[:self.fit+opts.interior_points]
        self.cut = n+3*self.fit
        if len(x):
            cm = field_matrix(s.mesh,s.current,s.magnetic,s.k,x,opts.threads,cancel)
            self.test = np.vstack([z,s.spacing*cm])
            del cm
        else:
            self.test = z
        del z
        check(cancel)
        q,self.r = thin_qr(self.test[:self.cut],cancel)
        self.qh = np.ascontiguousarray(q.conj().T)
        del q
        diag = abs(self.r.diagonal())
        pivot = float(diag.min()/diag.max())
        if pivot<1.e-10:
            raise ValueError("Ill-conditioned coupled conductor factor. Check conductor mesh and frequency")
        setup = perf_counter()-tic
        check(cancel)
        tic = perf_counter()
        self.probes = -s.spacing*_probe_volume(x,points,d,s.k,count,cancel,taps)
        self.c,detail = coupling(s,points,d,count,opts.threads,cancel,taps)
        xyz,owner,w,near,_ = taps
        lo = len(points)-near
        self.taps = xyz[lo:].copy(),owner[lo:].copy(),w[lo:].copy()
        if not np.isfinite(self.c).all() or not np.isfinite(self.probes).all():
            raise ValueError("Unresolved conductor and volume interaction. Refine or separate the interfaces")
        self.detail = info['conductor'] = dict(dof=n,fit_points=self.fit,held_points=len(x)-self.fit,
               cut_cell_order=s.order,
               pivot_ratio=pivot,surface_s=setup,coupling_s=perf_counter()-tic,
               transfer_bytes=self.c.nbytes+self.probes.nbytes,boundary_residual=0.,held_max=0.,
               stationary_residual=0.,**detail)
        self.signed = np.broadcast_to(np.array([1.,1.,1.,-1.,-1.,-1.])[:count],
                                      (len(points),count)).ravel()

    def incidence(self,direction,basis):
        d,b = direction[None],basis[None]
        wall = self.s
        rhs = waves(wall.mesh,wall.current,wall.k,d,b,magnetic=wall.magnetic,
                    threads=self.opts.threads,cancel=self.cancel)[0]
        phase = np.exp(1j*wall.k*(self.x@direction))
        impose = np.einsum('a,bj->ajb',phase,basis).reshape(-1,2)
        return np.vstack((rhs,-wall.spacing*impose))

    def replace_phase(self,phase,directions):
        """Apply the same cell test to external waves on cut cells."""
        xyz,ids,w = self.taps
        if len(ids):
            first = np.r_[0,np.flatnonzero(ids[1:]!=ids[:-1])+1]
            value = w*np.exp(1j*self.s.k*(directions@xyz.T))
            phase[...,ids[first]] = np.add.reduceat(value,first,axis=-1)

    def inverse(self,b):
        return solve_triangular(self.r,self.qh@b[:self.cut],check_finite=False,overwrite_b=True)

    def stationary(self,b,u):
        # K is the rectangular least-squares solution map, A selects
        # the boundary right side. The stationary reaction
        # A.T K + K.T A - K.T Z K is transpose symmetric even though
        # the individual CHIEF fit need not be. Apply both transpose
        # factors without conjugating the incident or receiving wave.
        residual = b[:self.n]-self.test[:self.n]@u
        dual = self.qh.T@solve_triangular(self.r,residual,trans='T',
                                         check_finite=False,overwrite_b=True)
        return u+dual[:self.n],dual[self.n:]

    def load(self,polarization):
        p = polarization.ravel()
        z = 1j*self.s.k*self.d**3*(self.c.T@(self.signed*p))
        return np.r_[z,self.probes@p]

    def feedback(self,b):
        current,dual = self.stationary(b,self.inverse(b))
        correction = self.probes[:3*self.fit].T@dual
        value = self.c@current+self.signed*correction/(1j*self.s.k*self.d**3)
        return value.reshape(-1,self.count)

    def check(self,b):
        u = self.inverse(b)
        residual = self.test@u-b
        defect = float(np.linalg.norm(residual[:self.n])/max(np.linalg.norm(b[:self.n]),1.e-100))
        err = np.linalg.norm(residual[self.cut:].reshape(-1,3),axis=1).max(initial=0.)/self.s.spacing
        record = self.detail
        record['boundary_residual'] = max(record['boundary_residual'],defect)
        record['held_max'] = max(record['held_max'],float(err))
        current,dual = self.stationary(b,u)
        defect = self.test[:self.n]@current+self.test[self.n:self.cut].T@dual-b[:self.n]
        rel = float(np.linalg.norm(defect)/max(np.linalg.norm(b[:self.n]),1.e-100))
        record['stationary_residual'] = max(record['stationary_residual'],rel)
        if not np.isfinite(rel) or rel>1.e-6:
            raise ValueError("Coupled stationary current failed the boundary residual check")
        return current,dual

    def radiation(self,u,directions,polar):
        wall = self.s
        current,dual = u
        w = waves(wall.mesh,wall.current,wall.k,directions,polar,
                  magnetic=wall.magnetic,
                  threads=self.opts.threads,cancel=self.cancel)[1]
        phase = np.exp(1j*wall.k*(directions@self.x[:self.fit].T))
        probe = phase@dual.reshape(-1,3)
        reaction = (w.T@current).reshape(-1,2)-wall.spacing*np.einsum('lji,li->lj',polar,probe)
        return (-1j/(wall.k*self.d**3))*reaction

    def report(self):
        if self.detail['held_max']>.15:
            self.info['alerts'].append("Volume and surface fields fail to cancel inside the conductor")
        if self.detail['boundary_residual']>.05:
            self.info['alerts'].append("Conductor boundary residual exceeds five percent")
        if self.detail['sliver_samples']:
            self.info['notes'].append("Used one-sided field samples on small volume slivers by the conducting surface")
