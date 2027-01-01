"""Sample distances in both directions between matching remeshed interfaces.

This checks the discrete input, after topology repair and any specified
coating offsets. It cannot measure error relative to an underlying CAD solid.
"""
from __future__ import annotations

import numpy as np

from .native import project
from .topology import check, edge_index, norm


_BATCH = 262144


def _groups(mesh):
    """Keep samples from jumping between nearby material boundaries."""
    order = np.argsort(mesh.block, kind='stable')
    tags = mesh.block[order]
    starts = np.r_[0, 1+np.flatnonzero(tags[:-1] != tags[1:]), len(tags)]
    return {int(tags[a]): order[a:b] for a, b in zip(starts, starts[1:])}


def _sites(mesh, where):
    faces = mesh.faces[where]
    p = mesh.points
    edges, _, boundary = edge_index(faces)
    rims = edges[np.diff(boundary) != 2]
    triangles = p[faces]
    return (triangles, p[rims[:, [0, 1, 1]]],
            [('center', triangles.mean(axis=1)),
             ('vertex', p[np.unique(faces)]),
             ('midpoint', (p[edges[:, 0]]+p[edges[:, 1]])*.5)])


def _sample(dest, sites, tag, log, cancel, collect=None):
    """Use a single tree for a group when practical, with cancellation boundaries."""
    lengths = np.cumsum([len(p) for _, p in sites])
    xyz = np.vstack([p for _, p in sites])
    log['samples'] += len(xyz)
    for begin in range(0, len(xyz), _BATCH):
        check(cancel)
        points = xyz[begin:begin+_BATCH]
        q, ids = project(dest, points)
        d = norm(points-q)
        if np.any(ids < 0) or not np.isfinite(d).all():
            raise ValueError("Could not check distances to the remeshed surface")
        if collect is not None:
            collect(points,q,d)
        hi = begin+len(d)
        lo = 0
        for end, (name, _) in zip(lengths, sites):
            if end > begin and lo < hi:
                value = d[max(lo-begin, 0):min(end, hi)-begin]
                log[name+'_m'] = max(log.get(name+'_m', 0.), float(value.max(initial=0.)))
            lo = end
        k = int(d.argmax())
        if d[k] > log.get('max_m', -1.):
            kind = sites[np.searchsorted(lengths, k+begin, side='right')][0]
            log.update(max_m=float(d[k]), boundary=tag, kind=kind,
                       source_m=points[k].tolist(), closest_m=q[k].tolist())
    check(cancel)


def _direct(source, dest, tag, log, cancel, collect=None):
    _, rim, sites = source
    triangles, other, _ = dest
    _sample(triangles, sites, tag, log, cancel, collect)
    if len(rim) and len(other):
        # Surface distances alone can miss a seam sliding in a plane.
        ends = rim[:, :2].reshape(-1, 3)
        _sample(other, [('rim_vertex', ends), ('rim_midpoint', rim[:, :2].mean(1))],
                tag, log, cancel, collect)


def compare(original, mesh, cancel=None, collect=None):
    """Return sampled maxima in meters. Match each boundary and its edge set."""
    check(cancel)
    a, b = _groups(original), _groups(mesh)
    if a.keys() != b.keys():
        raise ValueError("Remeshing lost or introduced an interface. Refine the mesh and check block labels")
    forward, reverse = dict(samples=0), dict(samples=0)
    unmatched = []
    for tag in a:
        check(cancel)
        left = _sites(original, a[tag])
        right = _sites(mesh, b[tag])
        if bool(len(left[1])) != bool(len(right[1])):
            unmatched.append(tag)
        _direct(left, right, tag, forward, cancel, collect)
        _direct(right, left, tag, reverse, cancel, collect)
        del left, right
    return dict(input_to_mesh=forward, mesh_to_input=reverse,
                max_m=max(forward['max_m'], reverse['max_m']),
                unmatched_rims=unmatched, boundaries=len(a))


def describe(data, wave):
    """Attach the physical scale per run. Retain the mesh cache in working axes."""
    return dict(data, input_to_mesh=data['input_to_mesh'].copy(),
                mesh_to_input=data['mesh_to_input'].copy(), max_rad=float(wave*data['max_m']))


def warnings(info, alerts):
    if info['unmatched_rims']:
        alerts.append("A boundary rim or junction disappeared or appeared during remeshing. "
                      "Check the interface labels and request shorter edges")
    if info['max_rad'] > .08:
        alerts.append("Sampled geometry error exceeds 0.08 radians. Refine the mesh")


class Misses:
    """Bound the memory used for proposed refinement centers.

    Include both ends of a large displacement, regardless of which
    direction produced it. Subsampling affects only where to try
    smaller triangles. Acceptance always rechecks the complete sets.
    """
    def __init__(self,limit,capacity=65536):
        self.limit = limit
        self.capacity = capacity
        self.count = 0
        self.groups = []

    def __call__(self,p,q,d):
        use = np.flatnonzero(d>self.limit*.8)
        if len(use):
            # Preserve at least one worst point in each oversized query.
            if len(use)>self.capacity:
                use = use[np.arange(self.capacity)*len(use)//self.capacity]
                use[0] = d.argmax()
            self.groups.extend([p[use],q[use]])
            self.count += 2*len(use)
            if self.count>2*self.capacity:
                self.groups = [self.points()]
                self.count = len(self.groups[0])

    def points(self):
        if not self.groups:
            return np.empty((0,3))
        points = np.unique(np.vstack(self.groups),axis=0)
        if len(points)>self.capacity:
            points = points[np.arange(self.capacity)*len(points)//self.capacity]
        return points


class Local:
    """Take the tighter of new local bounds and existing clearance or grading."""
    def __init__(self,base,points,h,limit,retain):
        from scipy.spatial import cKDTree
        if not len(points):
            raise ValueError("No refinement sites for a failed surface displacement check")
        self.base = base
        self.tree = cKDTree(points)
        self.size = h
        self.limit = limit
        self.pins = np.empty((0,3)) if base is None else base.pins
        if retain:
            self.pins = np.vstack([self.pins,points])
        self.retain = retain

    def sizes_at(self,p):
        bound = self.size+.34*self.tree.query(p)[0]
        return bound if self.base is None else np.minimum(bound,self.base.sizes_at(p))

    def motion(self,p):
        d = self.tree.query(p)[0]
        bound = (.0 if self.retain else .13*self.limit)+.025*d
        return bound if self.base is None else np.minimum(bound,self.base.motion(p))


def refine(original,h,wave,limit,sizing,build,cancel=None,progress=None,*,retain=False,attempts=4):
    """Refine the original skin near failed sites. Limit is a phase in radians."""
    from time import perf_counter
    history = []
    audit = 0.
    best = np.inf
    for level in range(attempts+1):
        check(cancel)
        mesh = build(sizing)
        check(cancel)
        tic = perf_counter()
        collects = Misses(limit/wave) if limit is not None else None
        info = compare(original,mesh,cancel,collects)
        audit += perf_counter()-tic
        if limit is None:
            return mesh,info,audit
        if info['unmatched_rims']:
            raise ValueError("A rim or junction changed during remeshing. Cannot verify its displacement")
        error = wave*info['max_m']
        best = min(best,error)
        record = dict(triangles=len(mesh.faces),max_m=info['max_m'],max_rad=float(error))
        history.append(record)
        if error<=limit:
            info['refinement'] = dict(limit_rad=limit,wave_number=float(wave),passes=history)
            return mesh,info,audit
        if level>=attempts:
            break
        sites = collects.points()
        local = h*.42*(.5**level)
        record.update(sites=len(sites),next_target_m=local)
        if progress:
            progress(f"Sampled geometry error {error:.4g} radians exceeds {limit:g}. "
                     f"Remeshing near {len(sites):,} sites with local target {local:.4g} m.")
        sizing = Local(sizing,sites,local,limit/wave,retain)
        del mesh,info,collects
    raise ValueError(f"Sampled geometry error did not meet {limit:g} radians after {len(history)} meshes. "
                     f"Best was {best:.4g} radians. Refine the input, reduce spacing or check surface labels")
