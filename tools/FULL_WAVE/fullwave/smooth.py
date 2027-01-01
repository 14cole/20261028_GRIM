"""A posteriori monostatic check for smooth isolated homogeneous bodies.

Fit local quadratics on the input one-ring. Test the projected displacement
by a reciprocal Maxwell stress jump. This module never replaces a field.
"""
from __future__ import annotations

from time import perf_counter

import numpy as np
from scipy.sparse import csr_matrix

from .assembly import quadrature
from .native import project
from .topology import edge_index,unit,norm,normals,check


def screen(scene,values,cancel):
    """Return per-block outward signs and inner coefficients on isolated surfaces."""
    if (scene.coating is not None or scene.kind=='sheet' or scene.mesh.joined or
            any('sheet' in spec or 'air' not in (spec['minus'],spec['plus'])
                for spec in scene.boundaries)):
        raise ValueError("smooth_check needs closed bodies directly in air without contacts, sheets or layers")
    coeff,sign = [],[]
    for wall,z in zip(scene.boundaries,values):
        direction = 1 if wall['plus']=='air' else -1
        medium = wall['minus'] if direction==1 else wall['plus']
        e,h = (0.,0.) if medium=='pec' else scene.materials[medium]
        if medium!='pec' and (e.real<=0. or h.real<=0. or z):
            raise ValueError("smooth_check requires positive real bulk properties or a scalar metal skin")
        coeff.append((e,h,1/e if e else 0.,1/h if h else 0.,z))
        sign.append(direction)
    coeff = np.asarray(coeff,complex)
    sign = np.asarray(sign)
    mesh = scene.mesh
    check(cancel)
    if np.bincount(mesh.faces.ravel()).max()>24:
        raise ValueError("smooth_check needs regular local patches. A vertex has over 24 incident faces")
    _,order,offsets = edge_index(mesh.faces)
    if (np.diff(offsets)!=2).any():
        raise ValueError("smooth_check needs two incident faces on every edge")
    a,b = order.reshape(-1,2).T//3
    block = mesh.block
    n = normals(mesh.triangles)*sign[block,None]
    check(cancel)
    if not np.array_equal(coeff[block[a]],coeff[block[b]]):
        raise ValueError("smooth_check cannot cross a material or impedance change")
    if np.einsum('ij,ij->i',n[a],n[b]).min()<.90:
        raise ValueError("smooth_check detected a crease or a coarse CAD surface. Supply a smoother tessellation")
    return mesh,sign,coeff


def estimate(cad,panels,unknowns,looks):
    # Include the current cache, lift temporary, moments, incident patches,
    # projection tree, and the short blocks used by SVD and stress evaluation.
    storage = 32*unknowns*looks+512*unknowns+1536*cad+1280*panels+128*2**20
    seconds = 2.e-4*panels+3.e-7*panels*looks+1.5e-6*cad
    return int(storage),float(seconds)


def _patches(mesh,incidence,touch,idx):
    """SVD fit of one height graph on each triangle and its neighboring vertices."""
    ring = (incidence[idx]@touch)@incidence
    count = np.diff(ring.indptr)
    if count.min()<6:
        raise ValueError("smooth_check could not find six distinct vertices for a local quadratic")
    cols = np.arange(count.max())[None,:]
    ids = ring.indices[ring.indptr[:-1,None]+np.minimum(count[:,None]-1,cols)]
    t = mesh.points[mesh.faces[idx]]
    center = t.mean(1)
    n = normals(t)
    u = unit(t[:,1]-t[:,0])
    axes = np.stack([u,np.cross(n,u),n],axis=2)
    offset = (mesh.points[ids]-center[:,None])@axes
    span = norm(offset).max(1)
    x,y,z = (offset/span[:,None,None]).transpose(2,0,1)
    a = np.stack([np.ones_like(x),x,y,x*x,x*y,y*y],axis=2)
    weight = (cols<count[:,None])/np.sqrt(.06+x*x+y*y)
    left,d,right = np.linalg.svd(a*weight[:,:,None],full_matrices=False)
    ratio = float((d[:,-1]/d[:,0]).min())
    if ratio<1.e-6:
        raise ValueError("smooth_check found an underdetermined patch of CAD vertices")
    rhs = np.einsum('nij,ni->nj',left,z*weight)/d
    q = np.einsum('nij,ni->nj',right,rhs)
    error = float((abs(np.einsum('nij,nj->ni',a,q)-z)*(cols<count[:,None])).max())
    if error>.03:
        raise ValueError("smooth_check found a poor quadratic fit. Inspect edges or refine the CAD surface")
    return center,axes,span,q,ratio,error


def _evaluate(p,n,c,frame,r,q,need_shear):
    """Signed height toward the graph and tangential trace-free curvature."""
    a,b,w = np.einsum('ni,nij->nj',(p-c)/r[:,None],frame).T
    z = q[:,0]+a*(q[:,1]+q[:,3]*a+q[:,4]*b)+b*(q[:,2]+q[:,5]*b)
    da = q[:,1]+2*q[:,3]*a+q[:,4]*b
    db = q[:,2]+2*q[:,5]*b+q[:,4]*a
    m = frame[:,:,2]-frame[:,:,0]*da[:,None]-frame[:,:,1]*db[:,None]
    length = norm(m)
    m /= length[:,None]
    cos = (n*m).sum(1)
    smallest = float(abs(cos).min())
    if smallest<.7:
        raise ValueError("smooth_check found a large normal disagreement. Inspect the gap or refine the mesh")
    height = r*(z-w)*cos/length
    shear = None
    if need_shear:
        tangent = np.eye(3)-m[:,:,None]*m[:,None,:]
        jac = tangent@frame[:,:,:2]
        hess = -np.stack([2*q[:,3],q[:,4],q[:,4],2*q[:,5]],1).reshape(-1,2,2)
        hess *= (np.sign(cos)/(r*length))[:,None,None]
        s = jac@hess@jac.swapaxes(1,2)
        shear = 2*s-np.trace(s,axis1=1,axis2=2)[:,None,None]*tangent
    return height,shear,smallest


def _moments(t,rule,k,coeff,velocity,shear):
    """Bilinear forms on unit-flux half functions, including charge terms."""
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    b = t-t.mean(1,keepdims=True)
    basis = (rule[:,:3]@b)[:,:,None]-b[:,None]
    w = velocity*rule[None,:,3]/(4.*np.pi*area[:,None])
    mass = (.25*k*k)*np.einsum('nq,nqij->nij',w,basis@basis.swapaxes(-1,-2))
    charge = w.sum(1)[:,None,None]
    e,h,ie,ih,z = coeff.T[:,:,None,None]
    electric = (1.-h)*mass-(1.-ie)*charge
    magnetic = (e-1.)*mass+(1.-ih)*charge
    if shear is not None:
        m = basis@shear@basis.swapaxes(-1,-2)
        electric += .25j*k*z*np.einsum('nq,nqij->nij',w,m)
    return electric,magnetic


def _build(p,cancel):
    mesh,sign,coeff = p.smooth
    rule = quadrature('twelve')
    f = mesh.faces
    incidence = csr_matrix((np.ones(f.size,bool),f.ravel(),np.arange(0,f.size+1,3)))
    touch = incidence.T.tocsr()
    cad = mesh.triangles
    reverse = sign[mesh.block]<0
    cad[reverse] = cad[reverse,::-1]
    t = p.mesh.triangles
    n = normals(t)*p.probe_sign[:,None]
    a = np.empty((len(t),3,3),complex)
    b = np.empty_like(a) if p.magnetic is not None else None
    height,residual,low,tilt = 0.,0.,1.,1.
    for start in range(0,len(t),4096):
        check(cancel)
        sub = slice(start,start+4096)
        x = rule[:,:3]@t[sub]
        nu = np.repeat(n[sub],len(rule),axis=0)
        _,hit = project(cad,x.reshape(-1,3),nu)
        if (hit<0).any():
            raise ValueError("smooth_check cannot identify an input face with a matching normal")
        hit = hit.reshape(x.shape[:2])
        for i in range(0,len(x),64):
            check(cancel)
            part = slice(i,i+64)
            selected = slice(start+i,start+min(i+64,len(x)))
            material = coeff[p.mesh.block[selected]]
            ids,lookup = np.unique(hit[part],return_inverse=True)
            take = lookup.ravel()
            if not np.all(material[:,None,:]==coeff[mesh.block[hit[part]]]):
                raise ValueError("smooth_check projected onto a different material. Inspect the gap")
            c,axes,r,q,condition,err = _patches(mesh,incidence,touch,ids)
            v,s,cos = _evaluate(x[part].reshape(-1,3),np.repeat(n[selected],len(rule),axis=0),
                                c[take],axes[take],r[take],q[take],bool(material[:,4].any()))
            height = max(height,float(abs(v).max()))
            low,residual,tilt = min(low,condition),max(residual,err),min(tilt,cos)
            left,right = _moments(t[selected],rule,p.k,material,v.reshape(-1,len(rule)),
                                  None if s is None else s.reshape(-1,len(rule),3,3))
            a[selected] = left
            if b is not None:
                b[selected] = right
    record = p.diagnostics['smooth_check']
    record.update(maximum_height_m=height,minimum_cosine=tilt,minimum_singular_ratio=low,
                  maximum_fit_residual=residual)
    return a,b


class Check:
    """Hold physical currents for the folded directions, then test each Jones response."""

    def __init__(self,p,looks,cancel):
        self.p = p
        self.cancel = cancel
        tic = perf_counter()
        self.electric,self.magnetic = _build(p,cancel)
        self.current = np.zeros((p.operator.size,2*looks),complex)
        p.diagnostics['smooth_check']['patch_seconds'] = perf_counter()-tic

    def observer(self,prior):
        def select(sl):
            extra = prior(sl) if prior is not None else None
            def take(lift,x):
                if extra is not None:
                    extra(lift,x)
                for i in range(0,x.shape[1],8):
                    check(self.cancel)
                    lo = 2*sl.start+i
                    hi = lo+min(8,x.shape[1]-i)
                    self.current[:,lo:hi] += lift@x[:,i:i+8]
            return take
        return select

    def evaluate(self,field,unfold):
        from .refinement import WEAK

        tic = perf_counter()
        y = self.current
        count = y.shape[1]//2
        delta = np.zeros((count,2,2),complex)
        step = max(1,min(32,96000//len(self.electric)))
        for i in range(0,count,step):
            for mapping,matrix in ((self.p.electric,self.electric),(self.p.magnetic,self.magnetic)):
                if matrix is None:
                    continue
                check(self.cancel)
                u = (mapping@y[:,2*i:2*(i+step)]).reshape(len(matrix),3,-1)
                x = u.reshape(len(matrix),3,-1,2)
                v = (matrix@u).reshape(x.shape)
                delta[i:i+step] += np.einsum('tina,tinb->nab',x,v)
        drive = abs(unfold(delta))[:,[0,1,0,1],[0,1,1,0]]
        if not np.isfinite(drive).all():
            raise ValueError("smooth_check failed to produce finite displacements")
        amplitude = abs(field)[:,[0,1,0,1],[0,1,1,0]]
        peak = float(amplitude.max())
        active = amplitude>peak*1.e-12
        mask = (drive>WEAK*amplitude)&active
        record = self.p.diagnostics['smooth_check']
        record.update(current_bytes=y.nbytes,maximum_change_m=float(drive.max()),
                      peak_m=peak,count=int(mask.sum()),samples=mask.size,
                      nulls=int((~active).sum()),null_change_m=float(drive[~active].max(initial=0.)),
                      flags_hex=np.packbits(mask,bitorder='little').tobytes().hex(),
                      reaction_seconds=perf_counter()-tic)
        if mask.any():
            j = int(np.argmax(np.where(mask,drive,-1.)))
            record.update(index=j,change_m=float(drive.flat[j]),field_m=float(amplitude.flat[j]))


def flags(info,shape):
    """Unpack diagnostic bits in C order, one frequency at a time."""
    item = info.get('smooth_check')
    if not isinstance(item,dict) or 'flags_hex' not in item:
        raise ValueError("No smooth_check results for this grid")
    n = int(np.prod(shape))
    code = item['flags_hex']
    if not isinstance(code,str) or len(code)!=2*((n+7)//8) or n!=item.get('samples'):
        raise ValueError("Invalid smooth_check grid length")
    raw = np.unpackbits(np.frombuffer(bytes.fromhex(code),dtype=np.uint8),bitorder='little')
    if len(raw)<n or raw[n:].any() or raw.sum()!=item.get('count'):
        raise ValueError("Invalid smooth_check flag count")
    return raw[:n].astype(bool).reshape(shape)


def summarize(info,axes):
    from .files import CHANNELS
    az,el = axes
    shape = len(az),len(el),4
    bits = np.zeros(shape,bool)
    candidates = []
    for row in (info,info.get('coarser')):
        if row is None:
            continue
        bits |= flags(row,shape)
        d = row['smooth_check']
        if d['count']:
            candidates.append(d)
        if d['null_change_m']>d['peak_m']*.001:
            row_alert = "Smooth surface displacement at a numerical zero exceeds 0.1% of peak"
            if row_alert not in info['alerts']:
                info['alerts'].append(row_alert)
    total = int(bits.sum())
    info['smooth_check']['combined_count'] = total
    if total:
        largest = max(candidates,key=lambda d:d['change_m'])
        i,j,k = np.unravel_index(largest['index'],shape)
        info['alerts'].append(f"Smooth surface sensitivity at {total} samples. "
                              f"Check {CHANNELS[k]} at az {az[i]:g}, el {el[j]:g} degrees "
                              "and inspect fullwave.review --motion")
