"""Off-surface checks of the exterior equivalence principle."""
from __future__ import annotations

import ctypes as ct
from time import perf_counter
import numpy as np

from .assembly import quadrature, _Rule, _Map, _parallel, reduce_rows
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
        self.field += self.modal[i]@x

    def finish(self):
        e = np.sqrt(np.sum(abs(self.field.reshape(len(self.x),3,-1))**2,axis=1))
        if not np.isfinite(e).all():
            raise ValueError("Nonfinite interior field check")
        self.samples += e.size
        self.squared += float(np.sum(e**2))
        if float(e.max())>self.worst:
            m,n = np.unravel_index(e.argmax(),e.shape)
            self.worst = float(e[m,n])
            self.location = self.x[m].tolist()
            self.direction = self.r[n//2].tolist()

    def report(self,p):
        p.diagnostics['interior'] = dict(points=len(self.x),samples=self.samples,
                max_field=self.worst,rms_field=(self.squared/max(1,self.samples))**.5,
                min_clearance_m=float(self.clearance.min()),worst_point_m=self.location,
                worst_direction=self.direction)
        if self.worst>.15:
            p.alerts.append(f"Exterior fields fail to cancel inside the body "
                            f"(maximum {self.worst:.3g} times the incident field). "
                            "Check mesh resolution, resonances and material interfaces")
