"""Assemble the alternative conforming thickness spaces for complete coatings."""
from contextlib import contextmanager
from unittest.mock import patch

import numpy as np
from scipy.sparse import coo_matrix,eye
from scipy.spatial import cKDTree

from fullwave import prisms,symmetry
from fullwave.assembly import fluxes
from fullwave.topology import check,norm
from .gradient_prism import element,EXTRA


class Shell(prisms.Shell):
    def __init__(self,dom,method):
        super().__init__(dom.boundary,dom.flux,dom.x,dom.volume)
        self.method = method
        self.quadratic = method=='quadratic'
        self.count = len(dom.boundary.points)

    @property
    def unknowns(self):
        return self.layers*(self.m*(1+self.quadratic)+2*self.count)


def assemble(dom,k,media,order=3,*,batch=1536,base=None,cancel=None):
    if len(media)!=dom.layers or base is not None:
        raise ValueError("Use a complete stack of regular wedges")
    m,n,layers = dom.m,dom.count,dom.layers
    edge = dom.flux.indices.reshape(-1,3)
    signs = dom.flux.data.reshape(-1,3)
    volume = 0.
    z = None
    minimum = np.inf
    for i,(eps,mu) in enumerate(media):
        skip = 0 if i else 3
        height = layers-1-i
        for start in range(0,len(edge),batch):
            check(cancel)
            sl = slice(start,start+batch)
            f,e,s = dom.boundary.faces[sl],edge[sl],signs[sl]
            v = f+layers*m+i*n
            ids = [e+(height+1)*m,e+height*m,v,v+layers*n]
            directions = [s,s,np.ones_like(v),np.ones_like(v)]
            if dom.quadratic:
                ids.append(e+layers*(m+2*n)+i*m)
                directions.append(s)
            d = np.hstack(ids)[:,skip:]
            sign = np.hstack(directions)[:,skip:]
            cell,amount,lo = element(dom.x[i,f],dom.x[i+1,f],k,eps,mu,order,cancel,method=dom.method)
            volume += amount
            minimum = min(minimum,lo)
            local = cell[:,skip:,skip:]*sign[:,:,None]*sign[:,None,:]
            left = np.broadcast_to(d[:,:,None],local.shape)
            part = coo_matrix((local.ravel(),(left.ravel(),left.transpose(0,2,1).ravel())),
                              shape=(dom.unknowns,)*2).tocsc()
            z = part if z is None else z+part
    if not np.isclose(volume,dom.volume,rtol=2.e-9,atol=0.):
        raise ValueError("Extended wedge volume disagrees with surface volume")
    return z,dict(volume_m3=dom.volume,integrated_m3=float(volume),min_det=float(minimum),
                  nnz=int(z.nnz),cells=len(edge)*layers,private=dom.unknowns-m)


def sectors(dom,sym,load,cancel=None):
    n = dom.unknowns+dom.m
    if sym.order==1:
        return [symmetry.Sector(np.arange(n),(eye(n,format='csr'),),np.ones(n))]
    skin = dom.boundary
    _,edges = fluxes(skin)
    direction = dom.flux.T@np.repeat(skin.triangles.mean(1),3,axis=0)
    tree = cKDTree(skin.points)
    def action(r):
        check(cancel)
        idx,sign = symmetry._edge_action(skin,sym,r,edges,direction,tree)
        point = tree.query((skin.points-sym.center)@r.T+sym.center)[1]
        for p in dom.x[:-1]:
            if norm((p-sym.center)@r.T+sym.center-p[point]).max()>skin.size*1.e-9:
                raise ValueError("Unequal inner prism skins under symmetry")
        tangential = sign*round(np.linalg.det(r))
        # A transverse flux and the derivative of a nodal scalar
        # potential have the same parity under a reflection.
        order = [(idx,sign)]+[(idx,tangential)]*dom.layers
        order.extend([(point,np.ones(len(point)))]*(2*dom.layers))
        if dom.quadratic:
            order.extend([(idx,tangential)]*dom.layers)
        offsets = np.cumsum([0]+[len(t) for t,_ in order])
        assert offsets[-1]==n
        vector = np.concatenate([offsets[i]+t for i,(t,_) in enumerate(order)])
        signs = np.concatenate([v for _,v in order])
        symmetry.verify_load(load,vector,signs)
        return vector,signs
    return symmetry._decompose(sym,action,n)


def supports(dom,edges):
    ports = [p[edges].mean(1) for p in dom.x[:0:-1]]
    nodes = [.5*(a+b) for a,b in zip(dom.x,dom.x[1:])]
    faces = [n[edges].mean(1) for n in nodes] if dom.quadratic else []
    return np.vstack([ports[0]]+ports+nodes+nodes+faces)


@contextmanager
def use(method):
    if method=='linear':
        yield
        return
    assert method in EXTRA
    original = prisms.system
    def build(dom,*args,**kwargs):
        with (patch.object(prisms,'assemble',assemble),patch.object(prisms,'sectors',sectors),
              patch.object(prisms,'supports',supports)):
            return original(Shell(dom,method),*args,**kwargs)
    with patch.object(prisms,'system',build):
        yield
