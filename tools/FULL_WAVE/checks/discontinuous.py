"""Nonmatching half-disks with a conservative weak divergence on the seam.

All sheet currents use RT0 halves. A seam half keeps its own integrated
outward current. Compare three closures and exact conforming subdivisions.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.sparse import coo_matrix,hstack

from fullwave.assembly import Operator,fluxes,waves
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.materials import ETA0
from fullwave.topology import index,edge_index

RADIUS = .096


def strip(inner,outer):
    """Triangulate concentric semicircles by merging their angular orders."""
    i = j = 0
    a,b = len(inner)-1,len(outer)-1
    while i<a or j<b:
        if i<a and (j==b or (i+1)*b<(j+1)*a):
            yield inner[i],outer[j],inner[i+1]
            i += 1
        else:
            yield inner[i],outer[j],outer[j+1]
            j += 1


def side(n,sign=1):
    """Grade toward the open rim. Use a different count on the other side."""
    if n<2:
        raise ValueError('At least two radial subdivisions are needed')
    half = []
    inner = np.zeros((1,3))
    for i in range(1,n+1):
        t = i/n
        radius = .15*t+.85*np.sin(.5*np.pi*t)
        count = max(3,round(np.pi*n*radius))
        theta = np.linspace(0.,np.pi,count+1)
        outer = np.column_stack([np.cos(theta),np.sin(theta),np.zeros(count+1)])*radius*RADIUS*sign
        outer[[0,-1],1] = 0.
        half.extend(strip(inner,outer))
        inner = outer
    return np.array(half)


def conform(a,b):
    """Split coarse seam edges into the exact common refinement on both sides."""
    joined = np.concatenate([a,b])
    on = joined[:,:,1]==0.
    cuts = np.unique(joined[on,0])
    result = []
    for tri,hit in zip(joined,on,strict=True):
        if hit.sum()<2:
            result.append(tri)
            continue
        j, = np.flatnonzero(~hit)
        left,right = tri[(j+1)%3],tri[(j+2)%3]
        lo,hi = sorted([left[0],right[0]])
        points = cuts[(cuts>=lo)&(cuts<=hi)]
        if left[0]>right[0]:
            points = points[::-1]
        result.extend([tri[j],[p,0.,0.],[q,0.,0.]] for p,q in zip(points[:-1],points[1:]))
    return index(np.array(result))


@dataclass
class Seam:
    halves: np.ndarray
    sides: np.ndarray
    length: np.ndarray
    overlap: np.ndarray
    lifting: np.ndarray
    jump: np.ndarray
    penalty: np.ndarray

    @property
    def size(self):
        return len(self.halves)


def broken(a,b):
    """Collect unknowns with outward flux on each half and construct both forms."""
    mesh = index(np.concatenate([a,b]))
    edges,slots,off = edge_index(mesh.faces)
    seam = (mesh.points[edges,1]==0.).all(1)
    if np.any(np.diff(off)[seam]!=1):
        raise ValueError('A broken interval already has identical endpoints on both sides')
    halves = slots[off[:-1][seam]]
    sides = (halves//3>=len(a))
    ends = np.sort(mesh.points[edges[seam],0],axis=1)
    lo,hi = ends.T
    length = hi-lo
    # An integral trace of one has constant density 1/length.
    overlap = np.minimum.outer(hi,hi)-np.maximum.outer(lo,lo)
    overlap = np.where(np.logical_xor.outer(sides,sides),np.maximum(overlap,0.),0.)
    if np.any(length<=0.) or not np.allclose(overlap.sum(1),length,atol=1.e-14,rtol=1.e-12):
        raise ValueError('The two seams must cover the same physical interval')
    size = len(halves)
    # The central outward flux on i is half of (u_i - u_j).
    # Add its difference from u_i to the integrated divergence.
    lifting = -.5*(np.eye(size)+overlap/length)
    first,second = np.nonzero(np.triu(overlap))
    jump = (np.eye(size)[first]+np.eye(size)[second])/length
    h = 2.*length[first]*length[second]/(length[first]+length[second])
    penalty = jump.T@((h*overlap[first,second])[:,None]*jump)
    extras = coo_matrix((np.ones(size),(halves,np.arange(size))),shape=(mesh.faces.size,size))
    base = fluxes(mesh)[0]
    return mesh,hstack([base,extras],format='csr'),Seam(halves,sides,length,overlap,lifting,jump,penalty)


def assembly(mesh,mapping,seam,k,wall,threads=1,*,high=True,central=True):
    """Correct both trial and test divergence, keeping ordinary vector moments."""
    z = np.full(len(mesh.faces),wall/ETA0) if wall else None
    op = Operator(mesh,mapping,k,sheet=z,high=high)
    op.reciprocal()
    matrix = op.submatrix(np.arange(op.size),threads=threads)
    if central and seam is not None:
        # Extract only the required scalar rows. Keep k and mu unchanged,
        # doubling the scalar prefactor by changing its separate eps argument.
        op.par[3] = .5
        s = slice(-seam.size,None)
        scalar = op.submatrix(np.arange(op.size)[s],threads=threads)-matrix[s]
        correction = seam.lifting.T@scalar
        matrix[s] += correction
        matrix[:,s] += correction.T
        matrix[s,s] += correction[:,s]@seam.lifting
    return matrix


def response(mesh,mapping,k,az,el,threads=1):
    r,pol = frame(az,el)
    return waves(mesh,mapping,k,r,pol,threads=threads)[0]


def far(k,b,x):
    return (-1j*k/(4*np.pi)*contract(b,x)).reshape(-1,4)[:,[0,3,1,2]]


def geometry(n,other,kind):
    a,b = side(n),side(other,-1.)
    if kind=='conform':
        mesh = conform(a,b)
        return mesh,fluxes(mesh)[0],None
    mesh,mapping,seam = broken(a,b)
    if kind=='slit':
        return mesh,mapping[:,:-seam.size],None
    return mesh,mapping,seam
