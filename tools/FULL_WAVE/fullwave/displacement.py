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


def _sample(dest, sites, tag, log, cancel):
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


def _direct(source, dest, tag, log, cancel):
    _, rim, sites = source
    triangles, other, _ = dest
    _sample(triangles, sites, tag, log, cancel)
    if len(rim) and len(other):
        # Surface distances alone can miss a seam sliding in a plane.
        ends = rim[:, :2].reshape(-1, 3)
        _sample(other, [('rim_vertex', ends), ('rim_midpoint', rim[:, :2].mean(1))],
                tag, log, cancel)


def compare(original, mesh, cancel=None):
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
        _direct(left, right, tag, forward, cancel)
        _direct(right, left, tag, reverse, cancel)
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
