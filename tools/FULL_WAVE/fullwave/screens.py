"""A zero-thickness conducting sheet on a material interface.

Split the electric traces, keep one tangential electric field (the
magnetic current). The difference between the electric traces gives
the physical sheet current. For a perfect conductor the two traces
decouple on the sheet and the magnetic current terminates at the rim.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix

from .topology import check, edge_index, norm


def _columns(fan):
    from .regions import _null
    links, values, magnetic = [], [], []
    # A finite wall supports a magnetic trace toward its propagation
    # medium. A separate graph node allows that trace to continue
    # through a material contact without entering an adjacent bare PEC.
    wall = object()
    for i,(a,b,kind) in enumerate(fan):
        if a==b:
            # The fields on both sides belong to a single region.
            # Only J_plus - J_minus radiates. Keeping two traces here
            # would introduce a nonradiating common current.
            links.append(('pec',a))
            values.append((i,0.,1.))
            magnetic.append(('pec',a))
            continue
        elif kind in (1,2):
            # A split is equivalent to two half currents ending at
            # the conductor node. The conductor stores the jump.
            links.extend([(a,'pec'),('pec',b)])
            values.extend([(i,0.,-1.),(i,1.,1.)])
        else:
            links.append((a,b))
            values.append((i,1.,0.))
        if kind==3:
            magnetic.append((wall,b))
        else:
            magnetic.append((a,b) if kind!=1 else (a,'pec'))
    electric = [[(values[k][0],v*values[k][1],v*values[k][2]) for k,v in column]
                for column in _null(links,False)]
    # A free PEC fin forces zero electric field along its contact
    # with any other interface. A finite resistance allows continuity.
    stop = any(a==b and kind==1 for a,b,kind in fan)
    return electric,[] if stop else _null(magnetic,True)


def fluxes(mesh,pairs,sheet,cancel,*,wall=None):
    """Return J_plus, J_plus minus J_minus, and M_plus in a common basis."""
    kind = [0 if z is None else 1 if z==0 else 2 for z in sheet]
    if wall is not None:
        for i in np.flatnonzero(wall):
            if kind[i] or pairs[i][0]!='pec':
                raise ValueError("A loaded opaque wall needs PEC on the minus side and no sheet")
            kind[i] = 3
    tags = [(*p,k) for p,k in zip(pairs,kind)]
    _,order,off = edge_index(mesh.faces)
    cache = {}
    j,d,m = ([],[],[]),([],[],[]),([],[],[])
    n = 0
    def add(target,row,value):
        if value:
            target[0].append(row)
            target[1].append(n)
            target[2].append(value)
    for i,(a,b) in enumerate(zip(off[:-1],off[1:])):
        if i%4096==0:
            check(cancel)
        local = order[a:b]
        fan = tuple(tags[l] for l in mesh.block[local//3])
        if fan not in cache:
            cache[fan] = _columns(fan)
        electric,magnetic = cache[fan]
        for column in electric:
            for side,v,w in column:
                add(j,local[side],v)
                add(d,local[side],w)
            n += 1
        for column in magnetic:
            for side,v in column:
                add(m,local[side],v)
            n += 1
    if not n or (not d[0] and 3 not in kind):
        raise ValueError("Screen has no free internal edge. Refine the conducting patch")
    def mapping(triplet):
        rows,columns,values = triplet
        matrix = coo_matrix((values,(rows,columns)),shape=(mesh.faces.size,n)).tocsr()
        matrix.eliminate_zeros()
        return matrix
    current,jump,field = mapping(j),mapping(d),mapping(m)
    types = np.asarray(kind)[mesh.block]
    if np.any(((types==1)|(types==2))&(np.diff(jump.indptr[::3])==0)):
        raise ValueError("A sheet triangle cannot carry a jump current. Refine the conducting patch")
    film = np.asarray([a!=b for a,b in pairs])[mesh.block]
    if np.any((types==2)&film&(np.diff(field.indptr[::3])==0)):
        raise ValueError("A resistive film triangle has no magnetic edge. Refine the conducting patch")
    if np.any((types==3)&(np.diff(field.indptr[::3])==0)):
        raise ValueError("A loaded wall triangle has no magnetic edge. Refine the coating patch")
    return current,jump,field


def loading(mesh,sheet,jump,magnetic,cancel,*,free=None):
    """Two trace loads at a material interface or one free sheet load."""
    value = np.array([z or 0. for z in sheet],complex)[mesh.block]
    return panel_loading(mesh,value,jump,magnetic,cancel,free=free)


def panel_loading(mesh,value,jump,magnetic,cancel,*,free=None):
    """Assemble the exact local mass term from panel impedances in units of eta0."""
    ids = np.flatnonzero(value!=0.)
    size = jump.shape[1]
    if not len(ids):
        return None
    result = csr_matrix((size,size),dtype=complex)
    for start in range(0,len(ids),8192):
        check(cancel)
        part = ids[start:start+8192]
        z = value[part]
        t = mesh.points[mesh.faces[part]]
        area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
        r = t.mean(1)[:,None]-t
        variance = (r*r).sum((1,2))/12
        gram = (r@r.transpose(0,2,1)+variance[:,None,None])/(4*area[:,None,None])
        index = np.arange(3*len(part)).reshape(-1,3)
        rows = np.repeat(index,3,axis=1).ravel()
        columns = np.tile(index,(1,3)).ravel()
        indices = (3*part[:,None]+np.arange(3)).ravel()
        if magnetic is None:
            terms = [(jump,z)]
        else:
            scale = .5 if free is None else np.where(free[mesh.block[part]],1.,.5)
            terms = [(jump,z*scale),(magnetic,-.5/z)]
        for mapping,weight in terms:
            local = mapping[indices]
            m = coo_matrix(((gram*weight[:,None,None]).ravel(),(rows,columns)),
                           shape=(len(indices),)*2).tocsr()
            result += local.T@(m@local)
    result.eliminate_zeros()
    return result
