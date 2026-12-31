"""Off-surface checks of the exterior equivalence principle."""
from __future__ import annotations

import ctypes as ct
from time import perf_counter
import numpy as np

from .assembly import quadrature, _Rule, _Map, _parallel, reduce_rows
from .blocked import product
from .native import I, library, project
from .topology import check, normals, norm, winding


def locations(t,h,count,cancel):
    """Choose separated points with clearance from a closed outward skin."""
    if not len(t) or count<=0:
        return np.empty((0,3)),np.empty(0)
    check(cancel)
    cum = np.cumsum(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])))
    # Deterministic area-weighted candidates with several inward offsets.
    rng = np.random.default_rng(16849)
    sampled = np.searchsorted(cum,cum[-1]*rng.random(5*count))
    face = t[sampled]
    depth = np.geomspace(2.,.012,7)*h
    x = (face.mean(1)[:,None,:]-depth[None,:,None]*normals(face)[:,None]).reshape(-1,3)
    near,ids = project(t,x)
    check(cancel)
    delta = x-near
    inside = np.sum(delta*normals(t[ids]),axis=1)<0.
    clearance = norm(delta)*inside
    keep = np.arange(len(face))*len(depth)+clearance.reshape(len(face),-1).argmax(1)
    x,clearance = x[keep],clearance[keep]
    sep = np.full(len(x),h)
    weight = np.minimum(clearance/h,1.)
    selected = []
    for _ in range(count):
        merit = weight*sep
        j = np.argmax(merit)
        if merit[j]<h*1.e-5:
            break
        selected.append(j)
        sep = np.minimum(norm(x-x[j]),sep if len(selected)>1 else np.inf)
    if not selected:
        return np.empty((0,3)),np.empty(0)
    x,clearance = x[selected],clearance[selected]
    valid = np.zeros(len(x),bool)
    for i in range(0,len(x),4):
        check(cancel)
        sl = slice(i,i+4)
        valid[sl] = np.abs(winding(t,x[sl])-1.)<1.e-4
    return x[valid],clearance[valid]


def field_matrix(mesh,electric,magnetic,k,points,threads=1,cancel=None):
    """Three Cartesian electric components per probe, no incident field."""
    t = np.ascontiguousarray(mesh.triangles,float)
    x = np.ascontiguousarray(points,float)
    if x.shape!=(len(x),3) or not len(x) or not k>0:
        raise ValueError("Expected nonempty 3-D off-surface observation points and positive k")
    if electric.shape[0]!=3*len(t) or (magnetic is not None and magnetic.shape!=electric.shape):
        raise ValueError("Invalid exterior trace for an interior field")
    a = _Map(electric)
    b = _Map(magnetic) if magnetic is not None else None
    n = a.a.shape[1]
    dst = np.zeros((3*len(x),n),complex)
    rule = quadrature('twelve')
    high = _Rule(len(rule),rule.ctypes.data)
    stop = I(0)
    lib = library()
    def block(first,end):
        status = lib.fw_probe(len(t),t.ctypes.data,ct.byref(a),ct.byref(b) if b is not None else None,
                              n,k,ct.byref(high),first,end,x.ctypes.data,dst.ctypes.data,ct.byref(stop))
        if status:
            raise InterruptedError("Field check canceled")
    _parallel(len(x),threads,block,stop,cancel)
    if not np.isfinite(dst).all():
        raise ValueError("Nonfinite off-surface integral. Check the smallest gap or panel")
    return dst


class Interior:
    """Accumulate the incident plus radiated field at noncollocation points."""
    def __init__(self,p,threads,stats,cancel):
        self.k = p.k
        self.stats,self.threads,self.cancel = stats,threads,cancel
        self.fit_count = 0
        self.worst = 0.
        self.location = self.direction = None
        self.samples = 0
        self.squared = 0.
        tic = perf_counter()
        t = p.mesh.triangles
        sign = p.probe_sign
        skin = np.concatenate([t[sign>0],t[sign<0,::-1]])
        self.x,self.clearance = locations(skin,p.spacing,p.probe_count,cancel)
        self.matrix = None
        if len(self.x):
            self.matrix = field_matrix(p.mesh,p.electric,p.magnetic,p.k,self.x,threads,cancel)
        stats.record('probe_setup',tic)

    def incident(self,r,pol):
        self.r = r
        phase = np.exp(1j*self.k*(self.x@r.T))
        self.field = np.einsum('dl,lpj->djlp',phase,pol).reshape(len(self.x)*3,-1)

    def observe(self,sl):
        if len(self.r)==1:
            if sl.start:
                return None
            cols = slice(None)
        else:
            cols = slice(2*sl.start,2*sl.stop)
        def add(lift,x):
            tic = perf_counter()
            projected = self.matrix if lift.shape[1]==self.matrix.shape[1] else reduce_rows(
                self.matrix,lift,self.threads,self.cancel)
            self.field[:,cols] += projected@x
            self.stats.record('probe_field',tic)
        return add

    def modes(self,modes):
        from scipy.fft import fft
        data = self.matrix[:,modes.index]*modes.sign
        self.matrix = None
        self.modal = fft(data,axis=1,overwrite_x=True,workers=self.threads).swapaxes(0,1)

    def add_mode(self,i,x):
        self.field += product(self.modal[i],x,self.cancel)

    def finish(self):
        held = self.field.reshape(len(self.x),3,-1)[self.fit_count:]
        e = np.sqrt(np.sum(abs(held)**2,axis=1))
        if not np.isfinite(e).all():
            raise ValueError("Nonfinite interior field check")
        self.samples += e.size
        self.squared += float(np.sum(e**2))
        if float(e.max())>self.worst:
            m,n = np.unravel_index(e.argmax(),e.shape)
            self.worst = float(e[m,n])
            self.location = self.x[self.fit_count+m].tolist()
            self.direction = self.r[n//2].tolist()

    def report(self,p):
        p.diagnostics['interior'] = dict(points=len(self.x)-self.fit_count,samples=self.samples,
                max_field=self.worst,rms_field=(self.squared/max(1,self.samples))**.5,
                min_clearance_m=float(self.clearance[self.fit_count:].min()),worst_point_m=self.location,
                worst_direction=self.direction)
        if self.worst>.15:
            p.alerts.append(f"Exterior fields fail to cancel inside the body "
                            f"(maximum {self.worst:.3g} times the incident field). "
                            "Check mesh resolution, resonances and material interfaces")


def sensitivity(result,correction):
    """Where would omitting the interior equations appreciably move a return?"""
    i,j = [0,1,0,1],[0,1,1,0]
    fitted = abs(result[:,i,j])
    original = abs((result+correction)[:,i,j])
    peak = max(float(fitted.max()),1.e-100)
    ratio = np.maximum(fitted,1.e-15*peak)/np.maximum(original,1.e-15*peak)
    db = abs(20.*np.log10(ratio))
    high = np.maximum(fitted,original)
    above = high>=.01*peak
    flagged = above&(db>1.)
    weak = ~above&(db>3.)
    return dict(max_db=float(db[above].max(initial=0.)),
                weak_max_db=float(db[~above].max(initial=0.)),
                over_1db_count=int(flagged.sum()),over_3db_count=int((above&(db>3.)).sum()),
                weak_over_3db_count=int(weak.sum()),
                visible_weak_over_3db_count=int((weak&(high>=1.e-4*peak)).sum()),
                over_1db_indices=np.argwhere(flagged)[:128].tolist(),
                weak_over_3db_indices=np.argwhere(weak)[:128].tolist())


class InteriorFit:
    """Least-squares interior equations using symmetric factors.

    C holds the first m rows of the probe matrix. For a symmetric Z
    write U = Z^-1 C^T and Y = Z^-1 conj(U). The minimizer of
    ||Zx-b||^2 + h^2 ||Cx+u||^2 is X - Y a, with X = Z^-1 b and
    (I/h^2 + U^T conj(U)) a = C X + u. Accumulate the small matrix
    and the effects of Y at probes and receivers block by block.
    """
    def __init__(self,owner,p,fit_count,looks,power=None):
        if owner is None or len(owner.x)<p.probe_count:
            raise ValueError("Too few interior points for both CHIEF fitting and independent checks. "
                             "Reduce chief_points or use a combined field")
        self.owner,self.p = owner,p
        self.power = power
        owner.fit_count = fit_count
        m = self.m = 3*fit_count
        self.gram = np.zeros((m,m),complex)
        self.update = np.zeros((len(owner.matrix),m),complex)
        self.receive = np.zeros((2*looks,m),complex)
        self.norm = np.zeros(owner.field.shape[1],float)
        self.extra = 0

    def begin(self,z,q,factor,stats,cancel,identity):
        d = q.multiplicity[:,None]
        self.basis = []
        for lift in q.lifts:
            check(cancel)
            start = perf_counter()
            projected = self.owner.matrix if identity else reduce_rows(
                self.owner.matrix,lift,self.owner.threads,cancel)
            stats.record('chief',start)
            # P^T P = D. The reduced solver maps g to (P^T Z P)^-1 D g.
            u = z.solve(projected[:self.m].T/d,stats,cancel,factor)
            v = z.solve(u.conj(),stats,cancel,factor)
            start = perf_counter()
            self.gram += u.T@(d*u.conj())
            self.update += projected@v
            self.basis.append(v)
            if self.power is not None:
                self.power.constraints(lift,v)
            self.extra += 2*self.m
            del u,v,projected
            stats.record('chief',start)

    def source(self,sl,b):
        if len(self.norm)==2:
            if sl.start:
                return
            cols = slice(None)
        else:
            cols = slice(2*sl.start,2*sl.stop)
        self.norm[cols] = np.linalg.norm(b,axis=0)

    def receiver(self,sl):
        out = self.receive[2*sl.start:2*sl.stop]
        def add(i,w):
            out[:] += w.T@self.basis[i]
        return add

    def release(self):
        self.basis = None

    def apply(self,result,mono):
        from scipy.linalg import cho_factor,cho_solve
        from .direct import contract
        start = perf_counter()
        owner,p,m = self.owner,self.p,self.m
        def maximum(x):
            return float(np.linalg.norm(x.reshape(-1,3,x.shape[1]),axis=1).max())
        before = maximum(owner.field[m:])
        fit_before = maximum(owner.field[:m])
        # Compare two independent contractions of C Z^-1 conj(U).
        diff = np.linalg.norm(self.update[:m]-self.gram)/max(np.linalg.norm(self.gram),1.e-100)
        h = p.spacing
        system = self.gram.copy()
        system.flat[::m+1] += 1./h**2
        try:
            a = cho_solve(cho_factor(system),owner.field[:m])
        except np.linalg.LinAlgError as exc:
            raise ValueError("Ill-conditioned CHIEF correction. Use combined-field testing") from exc
        correction = contract(self.receive.T,a,mono)
        result -= correction
        owner.field -= self.update@a
        if self.power is not None:
            self.power.correct(a)
        expected = np.sum(a.conj()*(self.gram@a),axis=0).real
        defect = float(np.max(np.sqrt(np.maximum(expected,0.))/np.maximum(self.norm,1.e-100)))
        change = float(abs(correction).max()/max(abs(result).max(),1.e-100))
        effect = sensitivity(result,correction)
        p.diagnostics['chief'] = dict(points=m//3,extra_columns=self.extra,weight_m=h,
            fit_before=fit_before,fit_after=maximum(owner.field[:m]),held_before=before,
            held_after=maximum(owner.field[m:]),relative_gram_difference=float(diff),
            boundary_correction=defect,relative_field_change=change,sensitivity=effect)
        if not np.isfinite(diff) or diff>2.e-4:
            raise ValueError("Reciprocal interior solves lost consistency. Use double precision or combined field")
        if defect>.02 or change>.1:
            p.alerts.append("Large CHIEF correction. Check the boundary and repeat with combined-field testing")
        if before>.15 or effect['over_1db_count'] or effect['visible_weak_over_3db_count']:
            p.alerts.append("The unconstrained field is sensitive to interior modes. "
                            "Check CHIEF sensitivity, refine or compare with the combined field")
        p.diagnostics['notes'].append("CHIEF least squares. Projected residuals apply to the subsidiary "
                                      "linear solves. Interior checks exclude all fitted points")
        owner.stats.record('chief',start)
