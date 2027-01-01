"""Conforming Maxwell wedges for a physical shell backed by a conductor.

A stack uses a common, oriented triangular mesh. Each adjacent pair of
surfaces spans one layer of covariant edge elements. Number all exterior
edges first. Removing the bottom tangential traces imposes a PEC core.
"""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.sparse import coo_matrix,csr_matrix,bmat,hstack,block_diag
from scipy.spatial import cKDTree

from . import symmetry
from .assembly import fluxes,quadrature,Operator
from .regions import RegionalOperator
from .topology import Mesh,orient,signed_volume,norm,check,index


G = np.array([[-1.,-1.,0.],[1.,0.,0.],[0.,1.,0.]])
T = np.array([0.,0.,1.])
J,K = [1,2,0],[2,0,1]


@dataclass
class Shell:
    boundary: Mesh
    flux: object
    x: np.ndarray
    volume: float

    @property
    def m(self):
        return self.flux.shape[1]

    @property
    def layers(self):
        return len(self.x)-1

    @property
    def unknowns(self):
        return self.layers*(self.m+len(self.boundary.points))


def shell(x,faces):
    x = np.asarray(x,float)
    if x.ndim!=3 or len(x)<2 or x.shape[-1]!=3 or not np.isfinite(x).all():
        raise ValueError('Give a conductor skin followed by a matching mesh at each height')
    b = Mesh(x[-1],np.array(faces,int,copy=True),np.zeros(len(faces),int))
    _,closed = orient(b)
    if not closed.all() or len(closed)!=1:
        raise ValueError('The prism option needs one closed exterior. Use the transmission solver for separate bodies')
    flux,_ = fluxes(b)
    if not np.all(np.diff(flux.indptr)==1):
        raise ValueError('Prisms need two faces per boundary edge')
    v = signed_volume(b.triangles)-signed_volume(x[0,b.faces])
    return Shell(b,flux,x,float(v))


def reference(l,w):
    """Tangential Whitney traces and normal linear nodal functions on the unit wedge."""
    h = l[J,None]*G[K]-l[K,None]*G[J]
    c = 2.*np.cross(G[J],G[K])
    spin = np.cross(T,h)
    return (np.vstack([(1.-w)*h,w*h,l[:,None]*T]),
            np.vstack([(1.-w)*c-spin,w*c+spin,np.cross(G,T)]))


def check_jacobian(bottom,delta):
    """The reference determinant is affine in triangle coordinates and quadratic in height."""
    u,v = bottom[:,1]-bottom[:,0],bottom[:,2]-bottom[:,0]
    a,b = delta[:,1]-delta[:,0],delta[:,2]-delta[:,0]
    def component(x):
        return np.sum(delta*x[:,None,:],axis=2)
    c0,c1,c2 = component(np.cross(u,v)),component(np.cross(a,v)+np.cross(u,b)),component(np.cross(a,b))
    pivot = np.zeros_like(c0)
    np.divide(-.5*c1,c2,where=c2>0.,out=pivot)
    pivot = np.clip(pivot,0.,1.)
    lo = np.minimum(c0,c0+c1+c2)
    lo = np.minimum(lo,c0+pivot*(c1+pivot*c2))
    scale = norm(u)*norm(v)*np.max(norm(delta),axis=1)
    if (lo<=1.e-11*scale[:,None]).any():
        raise ValueError('Layer prism turns inside out or degenerates')
    return float(lo.min())


def element(bottom,top,k,eps,mu,order,cancel=None,*,samples=None):
    if callable(eps)!=callable(mu):
        raise ValueError('Provide both prism material samplers or two scalars')
    delta = top-bottom
    detmin = check_jacobian(bottom,delta)
    local = np.zeros((len(top),9,9),complex)
    volume = 0.
    grid,weights = np.polynomial.legendre.leggauss(order)
    for w,weight in zip((grid+1.)*.5,weights*.5):
        t = bottom+w*delta
        jac = np.empty_like(t)
        jac[:,:2] = t[:,1:]-t[:,:1]
        for site in quadrature('six'):
            check(cancel)
            l = site[:3]
            jac[:,2] = l@delta
            det = np.linalg.det(jac)
            if not (det>0.).all():
                raise ValueError('Inverted prism')
            mass,curl = reference(l,w)
            # jac has covariant vectors in its rows. Contravariant
            # curls therefore use the matrix without transposing it.
            e = mass@np.linalg.inv(jac).transpose(0,2,1)
            h = (curl@jac)/det[:,None,None]
            weight3 = .5*site[3]*weight*det
            volume += weight3.sum()
            if callable(eps):
                points = l@t
                dielectric,magnetic = eps(points),mu(points)
                if samples is not None:
                    samples.observe((dielectric,magnetic))
                # No complex conjugate in the reciprocal weak form.
                curl_term = (h@np.linalg.inv(magnetic))@h.transpose(0,2,1)
                mass_term = (e@dielectric)@e.transpose(0,2,1)
                local += weight3[:,None,None]*(curl_term-k*k*mass_term)
            else:
                local += weight3[:,None,None]*((h@h.transpose(0,2,1))/mu-k*k*eps*(e@e.transpose(0,2,1)))
    return local,volume,detmin


def assemble(dom,k,media,order=3,*,batch=4096,base=None,cancel=None):
    if len(media)!=dom.layers:
        raise ValueError('Provide one epsilon and mu pair per prism layer')
    m,n = dom.m,len(dom.boundary.points)
    edge = dom.flux.indices.reshape(-1,3)
    signs = dom.flux.data.reshape(-1,3)
    v = 0.
    a = None
    minimum = np.inf
    tensors = []
    for i,(eps,mu) in enumerate(media):
        if callable(eps):
            from .prism_laws import Samples
            tensors.append(dict(interval=i))
        skip = 0 if i else 3
        height = dom.layers-1-i
        for start in range(0,len(edge),batch):
            check(cancel)
            sl = slice(start,start+batch)
            f = dom.boundary.faces[sl]
            d = np.column_stack([edge[sl]+(height+1)*m,edge[sl]+height*m,f+dom.layers*m+i*n])[:,skip:]
            sign = np.column_stack([signs[sl],signs[sl],np.ones_like(f)])[:,skip:]
            args = dom.x[i,f],dom.x[i+1,f],k,eps,mu,order
            if not i and base is not None:
                local,volume,dmin = base(sl,*args)
            elif callable(eps):
                stats = Samples()
                local,volume,dmin = element(*args,cancel=cancel,samples=stats)
                stats.include(tensors[-1])
                del stats
            else:
                local,volume,dmin = element(*args,cancel=cancel)
            v += volume
            minimum = min(minimum,dmin)
            local = local[:,skip:,skip:]*sign[:,:,None]*sign[:,None,:]
            ii = np.broadcast_to(d[:,:,None],local.shape)
            jj = np.broadcast_to(d[:,None,:],local.shape)
            z = coo_matrix((local.ravel(),(ii.ravel(),jj.ravel())),shape=(dom.unknowns,)*2).tocsc()
            a = z if a is None else a+z
    if not np.isclose(v,dom.volume,rtol=2.e-9,atol=0.):
        raise ValueError('Prism volume differs from enclosed shell volume')
    details = dict(volume_m3=dom.volume,integrated_m3=float(v),min_det=float(minimum),
                   nnz=int(a.nnz),cells=len(edge)*dom.layers,private=dom.unknowns-m)
    if tensors:
        details['tensor_intervals'] = tensors
    return a,details


def traces(mesh,pairs,media,subdivisions,cancel=None):
    """Read the matched triangle order of a complete uniform stack."""
    if len(pairs)<2 or pairs[0][0]!='pec' or pairs[-1][1]!='air':
        raise ValueError('Prisms require a complete layer from PEC to air')
    if any(a[1]!=b[0] for a,b in zip(pairs,pairs[1:])):
        raise ValueError('Prisms require ordered homogeneous layers')
    tags = [b for a,b in pairs[:-1]]
    rows = [np.flatnonzero(mesh.block==i) for i in range(len(pairs))]
    if not all(len(q)==len(rows[0]) for q in rows):
        raise ValueError('Prisms need identical tangential connectivity through the shell')
    skins = []
    for q in rows:
        check(cancel)
        skins.append(index(mesh.points[mesh.faces[q]]))
    outside = skins[-1]
    f = outside.faces
    coords = []
    for m in skins:
        check(cancel)
        if len(m.points)!=len(outside.points):
            raise ValueError('Layer vertex counts differ')
        ids = np.empty(len(outside.points),int)
        ids[f] = m.faces
        if not np.array_equal(ids[f],m.faces) or len(np.unique(ids))!=len(ids):
            raise ValueError('Prism layers have inconsistent vertex maps')
        coords.append(m.points[ids])
    paths = [np.linspace(a,b,subdivisions,endpoint=False) for a,b in zip(coords,coords[1:])]
    dom = shell(np.concatenate(paths+[outside.points[None]]),f)
    if not np.array_equal(dom.boundary.faces,f):
        raise ValueError('Outermost skin must point into air')
    return dom,[media[name] for name in tags for _ in range(subdivisions)],rows[-1]


def jumps(dom):
    """The skew half-jump matrix on the outer surface in sparse storage."""
    t = dom.boundary.triangles
    r = t.mean(1,keepdims=True)-t
    z = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    a = (r@np.cross(z[:,None],r).transpose(0,2,1))/(4.*norm(z)[:,None,None]**2)
    count = len(t)*3
    ii = np.arange(count).reshape(-1,3)
    c = coo_matrix((a.ravel(),(np.repeat(ii,3,axis=1).ravel(),np.tile(ii,(1,3)).ravel())))
    h = dom.flux.T@c@dom.flux
    return (h-h.T)*.5


def sectors(dom,sym,load,cancel=None):
    """J is polar. Tangential electric DOFs are axial fluxes, transverse ones scalars."""
    m = dom.m
    n = dom.unknowns+m
    if sym.order==1:
        from scipy.sparse import eye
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
            check(cancel)
            if norm((p-sym.center)@r.T+sym.center-p[point]).max()>skin.size*1.e-9:
                raise ValueError('Inner skin changes under the rotation or reflection')
        ids = [idx]+[idx+(i+1)*m for i in range(dom.layers)]
        ids.extend(point+(dom.layers+1)*m+i*len(point) for i in range(dom.layers))
        vector = np.concatenate(ids)
        signs = np.r_[sign,np.tile(sign*round(np.linalg.det(r)),dom.layers),
                      np.ones(dom.layers*len(point))]
        try:
            symmetry.verify_load(load,vector,signs)
        except symmetry.IncompatibleBasis as exc:
            raise symmetry.IncompatibleBasis('Symmetry changes the integrated prism material') from exc
        return vector,signs
    return symmetry._decompose(sym,action,n)


def supports(dom,edges):
    """Use edge centers, then transverse midpoints, for the spatial sorting only."""
    outer = dom.x[-1][edges].mean(1)
    return np.vstack([outer]+[p[edges].mean(1) for p in dom.x[:0:-1]]+
                     [.5*(a+b) for a,b in zip(dom.x,dom.x[1:])])


def system(dom,sym,k,media,high,region_rows=None,faces=None,*,order=3,base=None,cancel=None):
    """Keep the sparse block intact. Interior degrees have no radiating map."""
    tic = perf_counter()
    m = dom.m
    n = dom.unknowns+m
    h,stats = assemble(dom,k,media,order,base=base,cancel=cancel)
    if not np.isfinite(h.data).all():
        raise ValueError("The layer element matrix is nonfinite. Check geometry and material scales")
    check(cancel)
    cross = hstack([jumps(dom),csr_matrix((m,n-2*m))],format='csr')
    load = bmat([[None,cross],[cross.T,1j/k*h]],format='csr')
    load.sum_duplicates()
    load.eliminate_zeros()
    local = perf_counter()
    del h,cross
    check(cancel)
    groups = sectors(dom,sym,load,cancel)
    check(cancel)
    orbit = perf_counter()
    trace = hstack([block_diag([dom.flux,dom.flux]),csr_matrix((2*dom.flux.shape[0],n-2*m))],format='csr')
    outside = Operator(dom.boundary,trace,k,high=high,both=True)
    op = RegionalOperator([outside],load)
    op.locations = supports(dom,fluxes(dom.boundary)[1])
    j,u = trace[:dom.flux.shape[0]],trace[dom.flux.shape[0]:]
    if region_rows is not None:
        # Fields and interior probes use the complete interface list.
        # All supports buried strictly below the outer boundary are dark.
        ids = (3*region_rows[:,None]+np.arange(3)).ravel()
        scatter = coo_matrix((np.ones(len(ids)),(ids,np.arange(len(ids)))),shape=(3*faces,len(ids)))
        j,u = (scatter@j).tocsr(),(scatter@u).tocsr()
    stats.update(local_s=local-tic,symmetry_s=orbit-local,setup_s=perf_counter()-tic,
                 dof=n,load_nnz=int(load.nnz),surface_edges=m,
                 sector_sizes=[len(g.rows) for g in groups])
    return (op,j,u,groups),stats


def reflection(k,layers,degrees,depth=0,cancel=None):
    """TE and TM tangential reflection, exact or with depth equal intervals.

    Propagate (E_t, A E_t'/k) from the PEC, where A = 1/mu for TE
    and A = eps/(eps mu - sin(theta)^2) for TM. Never divide by the
    axial wavenumber, which may vanish at a critical angle.
    """
    angle = np.deg2rad(np.asarray(degrees,float).reshape(-1))
    y = np.stack([np.cos(angle),1./np.cos(angle)],axis=1)
    q2 = np.sin(angle)**2
    field = np.zeros(y.shape,complex)
    derivative = np.ones_like(field)
    for d,eps,mu in layers:
        check(cancel)
        kh = k*d/max(depth,1)
        u = kh*np.stack([mu+0.*q2,mu-q2/eps],axis=1)
        v = kh*np.stack([eps-q2/mu,eps+0.*q2],axis=1)
        arg = u*v
        if depth:
            # Condensed transfer of a linear interval. Its denominator
            # 1+arg/6 is common to E and D and cancels in reflection.
            a,b,c = 1.-arg/3.,u,-v*(1.-arg/12.)
        else:
            z = np.sqrt(arg.astype(complex))
            # Scale out exp(abs(Im z)) to avoid overflow in thick absorbers.
            p = np.exp(1j*z-abs(z.imag))
            m = np.exp(-1j*z-abs(z.imag))
            s = np.ones_like(z)
            np.divide(p-m,2j*z,where=abs(z)>1.e-9,out=s)
            a,b,c = .5*(p+m),u*s,-v*s
        for _ in range(max(1,depth)):
            field,derivative = a*field+b*derivative,c*field+a*derivative
            scale = np.maximum(abs(field),abs(derivative))
            field /= scale
            derivative /= scale
    return (1j*y*field-derivative)/(1j*y*field+derivative)


def depth_check(k,layers,intervals,cancel=None):
    """Screen phase and amplitude on a locally flat stack at sampled incidence angles."""
    degrees = np.arange(0.,85.5,.5)
    with np.errstate(all='ignore'):
        control = reflection(k,layers,degrees,cancel=cancel)
        value = reflection(k,layers,degrees,intervals,cancel=cancel)
    error = abs(control-value)
    if not np.isfinite(error).all():
        raise ValueError('Could not check the electrical thickness. Use transmission surfaces')
    i,j = np.unravel_index(int(np.argmax(error)),error.shape)
    peak = float(error[i,j])
    return dict(maximum=peak,normal=float(np.max(error[0])),
                angle_deg=float(degrees[i]),polarization=('TE','TM')[j],
                samples=error.size,threshold=.01)


def tilted_transfer(k,layers,intervals,slopes,cancel=None):
    """Normal incidence on a uniform stack sheared in the direction of E.

    In each interval the transverse coefficient removes the mean of
    s E_t. The leftover squared variation contributes s²/12 times the
    squared difference of the tangential traces to the mass form.
    Keep the transfer homogeneous to avoid dividing by small pivots.
    """
    slope2 = np.square(np.asarray(slopes,dtype=float))
    value = np.zeros_like(slope2,dtype=complex)
    flux = np.ones_like(value)
    for d,eps,mu in layers:
        h = k*d/intervals
        u,v = h*mu,h*eps
        alpha = 1.-u*v*slope2/12.
        a,b,c = alpha-u*v/3.,u,-v*(alpha-u*v/12.)
        for _ in range(intervals):
            check(cancel)
            value,flux = a*value+b*flux,c*value+a*flux
            scale = np.maximum(abs(value),abs(flux))
            value /= scale
            flux /= scale
    return (1j*value-flux)/(1j*value+flux)


def shear_check(dom,k,layers,intervals,cancel=None):
    """Screen the range of generator slopes at the two ends of a matched stack."""
    maximum = 0.
    faces = dom.boundary.faces
    for start in range(0,len(faces),4096):
        check(cancel)
        f = faces[start:start+4096]
        a,b = dom.x[0,f],dom.x[-1,f]
        step = b-a
        for x in (a,b):
            n = np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])
            normal = np.sum(step*n[:,None,:],axis=2)
            if np.any(normal<=0.):
                raise ValueError("A layer edge does not advance out of its end face. Check the miter")
            tangent = np.linalg.norm(np.cross(step,n[:,None,:]),axis=2)
            maximum = max(maximum,float(np.max(tangent/normal)))
    slopes = np.linspace(0.,maximum,65)
    with np.errstate(all='ignore'):
        reflected = tilted_transfer(k,layers,intervals,slopes,cancel)
        change = abs(reflected-reflected[0])
    if not np.isfinite(change).all():
        raise ValueError("Tilted prism check is singular. Use surface transmission")
    i = int(change.argmax())
    return dict(maximum_slope=maximum,maximum_change=float(change[i]),
                worst_slope=float(slopes[i]),samples=len(slopes),threshold=.01)


def load_system(mesh,sym,k,stack,pairs,materials,intervals,high,budget,cancel,progress):
    """Attach an edge-element interior to the exterior operator on the offset skin.

    The face order comes from UniformStack.remesh. Repeated named interfaces
    within a stack may have the same block ID. Never merge separate heights.
    """
    from dataclasses import replace
    check(cancel)
    blocks,depths = stack.blocks,stack.depths
    levels = len(blocks)
    if levels<2 or len(depths)!=levels:
        raise ValueError("The prism option needs at least one complete material layer")
    count,leftover = divmod(len(mesh.faces),levels)
    if (leftover or depths[0]!=0. or
            not np.array_equal(mesh.block,np.repeat(blocks,count))):
        raise ValueError('The prism interior needs matching interfaces on a complete coating')
    sides = [pairs[i] for i in blocks]
    if any(sides[i][1]!=sides[i+1][0] for i in range(levels-1)):
        raise ValueError('Missing or unordered layer in the prism interior')
    cells = count*(levels-1)*intervals
    # Local nine-by-nine complex terms, their sparse sum, transposed
    # traces, symmetry checks and copies during sparse arithmetic.
    slots = cells*81+count*18
    setup_bytes = 100_000_000+slots*128+(cells+len(mesh.faces))*1000
    if setup_bytes>budget or slots>=2**31:
        raise ValueError(f'The {cells:,} layer prisms need about {setup_bytes/1.e9:.2f} GB '
                         'during setup or exceed the sparse index limit. Reduce prism_intervals '
                         'or use the surface transmission equations')
    if progress:
        progress(f"Preparing {cells:,} layer prisms. Setup may use {setup_bytes/1.e9:.2f} GB.")
    layers = [(d,*materials[b]) for d,(_,b) in zip(np.diff(depths),sides[:-1],strict=True)]
    if any(d<=0 or not np.isfinite(d) for d,*_ in layers):
        raise ValueError('Prism layer thickness must be positive')
    spatial = any(callable(eps) for _,eps,mu in layers)
    if not spatial:
        estimate = depth_check(k,layers,intervals,cancel)
    numbered = replace(mesh,block=np.repeat(np.arange(levels),count))
    dom,properties,rows = traces(numbered,sides,materials,intervals,cancel)
    check(cancel)
    args,stats = system(dom,sym,k,properties,high,rows,len(mesh.faces),cancel=cancel)
    stats.update(intervals=intervals,materials=levels-1,
                 setup_bytes=setup_bytes,thickness_m=np.diff(depths).tolist())
    if spatial:
        from .prism_laws import report
        stats['tensor_check'] = report(dom,properties,stats,k,cancel)
    else:
        stats.update(depth_check=estimate,shear_check=shear_check(dom,k,layers,intervals,cancel))
    return args,stats
