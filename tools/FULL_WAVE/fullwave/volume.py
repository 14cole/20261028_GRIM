"""Free-space volume integral equation for spatially varying reciprocal media.

Cell-centered electric and magnetic polarization, exact static cuboid
source integration and zero-padded FFT convolution. Distances are meters.
"""
from __future__ import annotations

from dataclasses import replace
from inspect import signature
from itertools import product
import math
from time import perf_counter

import numpy as np
from scipy.fft import fft, ifft, next_fast_len
from scipy.sparse.linalg import LinearOperator, gmres

from .files import frame, Result
from .materials import C0, bulk
from . import recurrence,subcell
from .spatial import sampler,medium_key
from .native import project,multiply_spectrum
from .regions import incidence_sign, prepare_regions, sides
from .topology import check, normals, norm, signed_volume


# The relative threshold was called tol through SciPy 1.11. Determine
# the keyword without catching TypeError from the user's operator.
_GMRES_RELATIVE = 'rtol' if 'rtol' in signature(gmres).parameters else 'tol'


def variable(materials):
    """Detect nonuniform property models. Also allow explicit volume tests."""
    for spec in materials.values():
        if isinstance(spec, dict) and any(callable(v) or isinstance(v, dict) for v in spec.values()):
            return True
    return False


def properties(spec, points, ghz, root, key):
    a = sampler(spec,ghz,root,key)(points)
    return subcell.validate(a,key)


def fraction(t,shape,lower,cell,samples=None,cancel=None):
    """Cell fractions by signed flux, exact for planar input in real arithmetic.

    The previous samples argument is accepted for older diagnostic scripts.
    """
    from .native import cell_flux
    if not cell>0. or not np.isfinite(cell):
        raise ValueError("Volume cell width must be positive and finite")
    check(cancel)
    t = np.asarray(t,dtype=float)
    flux = cell_flux((t-lower)/cell,shape,cancel)
    result = np.cumsum(flux[:,:,::-1],axis=2)[:,:,::-1][:,:,1:]
    if not np.isfinite(result).all() or result.min() < -1.e-8 or result.max()>1.+1.e-8:
        raise ValueError("Inconsistent material fill. Check region orientation and overlapping solids")
    return np.clip(result,0.,1.)


def _material_fraction(skin,shape,lower,d,samples,cancel,name,info):
    exact = signed_volume(skin)
    f = fraction(skin,shape,lower,d,samples,cancel)
    observed = f.sum()*d**3
    if not exact>0 or abs(observed-exact)>5.e-8*exact:
        raise ValueError(f"Cell volumes do not close for {name!r}. Check the geometry, scale or grid bounds")
    if info is not None:
        info.setdefault('cell_fractions',{})[name] = dict(
            signed_m3=float(exact),grid_m3=float(observed),
            relative_error=float(abs(observed-exact)/exact),
            occupied=int(np.count_nonzero(f>1.e-10)))
    return f


def _static(x):
    """Integral of Hessian(1/4πR) over the unit source cell, including the delta."""
    t = np.zeros((len(x),3,3))
    for corner in product((-1.,1.), repeat=3):
        u = x+.5*np.array(corner)
        r = norm(u)
        c = np.prod(corner)/(4*np.pi)
        for i in range(3):
            j,k = (i+1)%3,(i+2)%3
            t[:,i,i] -= c*np.arctan((u[:,j]*u[:,k])/(u[:,i]*r))
            t[:,j,k] += c*np.arcsinh(u[:,i]/np.hypot(u[:,j],u[:,k]))
    for i in range(3):
        t[:,(i+2)%3,(i+1)%3] = t[:,(i+1)%3,(i+2)%3]
    return t


def _dynamic(x, kd, subtract=False):
    r = norm(x)
    n = x/r[:,None]
    z = kd*r
    wave = np.exp(-1j*z)
    scale = 1/(4*np.pi*r**3)
    radial = (3+3j*z-z*z)*wave
    isotropic = (z*z-1-1j*z)*wave
    if subtract:
        radial -= 3.
        isotropic += 1.
    t = ((scale*isotropic)[:,None,None]*np.eye(3) +
         (scale*radial)[:,None,None]*n[:,:,None]*n[:,None,:])
    # c cross q contributes to E, -c cross p to eta0 H.
    curl = (1j*z*(1+1j*z)*wave*scale)[:,None]*n
    return t, curl


def kernel(x, kd):
    """Dyadic and curl coefficients at integer grid offsets x."""
    near = np.max(abs(x),axis=1)<=3
    t,c = np.empty((len(x),3,3),complex),np.empty((len(x),3),complex)
    t[~near], c[~near] = _dynamic(x[~near],kd)
    y = x[near]
    inner = _static(y).astype(complex)
    cross = np.zeros_like(y,dtype=complex)
    g,w = np.polynomial.legendre.leggauss(4)
    for i,j,k in product(range(4),repeat=3):
        u = y+.5*g[[i,j,k]]
        weight = w[i]*w[j]*w[k]/8
        d,h = _dynamic(u,kd,True)
        inner += weight*d
        cross += weight*h
    t[near], c[near] = inner, cross
    return t,c


class Convolution:
    """Block Toeplitz dyad with a circulant embedding and no periodic images."""
    def __init__(self, shape, kd, active, magnetic, cancel=None):
        self.shape = tuple(next_fast_len(2*s-1) for s in shape)
        self.mean_update = None
        self.direction_source = None
        self.components = 6 if magnetic else 3
        self.index = tuple(np.asarray(active).T)
        self.cancel = cancel
        self.grid = tuple(shape)
        from .octant import spectrum
        self.spectrum,self.self_term = spectrum(self.shape,self.grid,kd,magnetic,cancel,kernel)

    def apply(self, u):
        # Only the unpadded y and z ranges are occupied when transforming
        # x. After the y transform all z padding is still zero. Reverse
        # this order to avoid producing values outside the requested box.
        check(self.cancel)
        _,y,z = self.grid
        data = np.zeros((self.components,*self.shape),complex)
        data[(slice(None),*self.index)] = u.T
        for block,axis in ((data[:,:,:y,:z],1),(data[:,:,:,:z],2),(data,3)):
            check(self.cancel)
            block[:] = fft(block,axis=axis,overwrite_x=True)
        check(self.cancel)
        multiply_spectrum(self.spectrum,data,octant=True)
        for block,axis in ((data,3),(data[:,:,:,:z],2),(data[:,:,:y,:z],1)):
            check(self.cancel)
            block[:] = ifft(block,axis=axis,overwrite_x=True)
        field = data[(slice(None),*self.index)].T
        if self.mean_update is not None:
            # The static diagonal kernels act identically on P and M.
            field += (u.sum(0).reshape(-1,3)@self.mean_update).ravel()
        return field


def _exterior(mesh,pairs,combined,shape,lower,d,samples,cancel):
    """Fraction of each volume cell outside the conducting substrate."""
    if not any('pec' in pair for pair in pairs):
        return None
    t = mesh.triangles
    sign = np.array([incidence_sign(pair,'pec') for pair in pairs])[mesh.block]
    metal = np.concatenate([t[sign<0],t[sign>0,::-1]])
    fraction_pec = fraction(metal,shape,lower,d,samples,cancel)
    if np.max(combined+fraction_pec)>1.000001:
        raise ValueError("The volume grid places material inside a conductor. Check interface labels")
    return np.maximum(combined,1.-fraction_pec)


def _cut_contrast(chi,v,normal):
    """Static self-field of a partial cell next to a PEC wall.

    Approximate its exterior by a unit square slab of thickness v
    normal to the interface. For a uniform polarization the normal
    depolarization factor at the center is the solid angle subtended
    by the two end faces divided by 4 pi. The trace is one. Remove
    the cube's self-field, which remains in the FFT matrix product.
    """
    cut = v<1.-1.e-12
    if not cut.any():
        return chi
    f = v[cut]
    nn = normal[cut,:,None]*normal[cut,None,:]
    axial = 2./np.pi*np.arctan2(1.,f*np.sqrt(2.+f*f))
    lateral = .5*(1.-axial)
    delta = ((axial-lateral)[:,None,None]*nn+(lateral-f/3.)[:,None,None]*np.eye(3))/f[:,None,None]
    chi[cut] = np.linalg.solve(np.eye(3)+chi[cut]@delta[:,None],chi[cut])
    return chi


def _fraction_normals(f,flat,active,cancel):
    """Outward direction from centered neighbor differences in a single solid.

    A neighbor beyond the computational box is air. An unresolved
    direction gives a zero dyad, equivalent to a volume average of
    the local susceptibilities. Keep the count for the caller.
    """
    data = f.ravel()
    offsets = (f.shape[1]*f.shape[2],f.shape[2],1)
    normals = np.zeros((len(flat),3))
    ambiguous = 0
    for start in range(0,len(flat),65536):
        check(cancel)
        chunk = slice(start,start+65536)
        ii = flat[chunk]
        direction = normals[chunk]
        for axis,(width,stride) in enumerate(zip(f.shape,offsets)):
            coord = active[chunk,axis]
            left = coord>0
            right = coord<width-1
            direction[left,axis] = data[ii[left]-stride]
            direction[right,axis] -= data[ii[right]+stride]
        # Two cell widths separate the samples. Normalize only if
        # the centered derivative is larger than 1e-7 in cell units.
        length = norm(direction)
        valid = length>2.e-7
        direction[valid] /= length[valid,None]
        direction[~valid] = 0.
        part = data[ii]
        ambiguous += int(np.count_nonzero(~valid & (part>1.e-7) & (part<1.-1.e-7)))
    return normals,ambiguous


def _domain(mesh,pairs,media,shape,d,lower,samples,cancel,info,mean_cache,threads):
    fills = {}
    combined = np.zeros(shape)
    t = mesh.triangles
    for name in media:
        sign = np.array([incidence_sign(pair,name) for pair in pairs])[mesh.block]
        if not sign.any():
            continue
        skin = np.concatenate([t[sign<0], t[sign>0,::-1]])
        f = _material_fraction(skin,shape,lower,d,samples,cancel,name,info)
        combined += f
        mask = f.ravel()>1.e-10
        bounds = skin.min(axis=(0,1)),skin.max(axis=(0,1))
        fills[name] = np.flatnonzero(mask),f.ravel()[mask],bounds
    if combined.max()>1.000001:
        raise ValueError("Volume regions overlap. Split the interfaces")
    flat = np.flatnonzero(combined>1.e-10)
    if not len(flat):
        raise ValueError("No material cells were resolved")
    active = np.column_stack(np.unravel_index(flat,shape))
    points = lower+(active+.5)*d
    # Free current sheets have no bulk contrast and must not tilt
    # the laminate in a nearby partially occupied cell. A separate
    # metal body in air also has no material on its boundary.
    resolution = (info or {}).get('volume_resolution',{})
    if resolution.get('interface_normal')=='fraction_gradient':
        normal,lost = _fraction_normals(combined,flat,active,cancel)
        resolution['ambiguous_normals'] = lost
        if info.get('static_mean',{}).get('enabled'):
            from .mean_field import measure
            if len(fills)!=1 or mean_cache is None:
                raise ValueError("Mean polarization requires one fixed uniform volume boundary")
            measure(info,skin,combined,active,normal,mean_cache,threads,cancel)
        if lost:
            info['alerts'].append(f"Unresolved interface direction in {lost} partial cells. "
                                  "Used a volume average there. Increase volume_cells")
    else:
        interface = t[np.array([a!=b and (a in media or b in media)
                                for a,b in pairs])[mesh.block]]
        nearest,faces = project(interface,points)
        normal = normals(interface)[faces]
        if len(fills)==1:
            name = next(iter(fills))
            if all(set(pair)=={name,'air'} for pair in pairs):
                from .grid_boundary import refine
                state = refine(mesh,lower+.5*d*np.array(shape),shape,active,
                               fills[name][1],normal,points,nearest,d,cancel)
                if state and info is not None:
                    info['interface_projection'] = state
    external = _exterior(mesh,pairs,combined,shape,lower,d,samples,cancel)
    return active,points,fills,flat,normal,external


def _grid(mesh, pairs, media, ghz, root, shape, d, lower, samples, cancel,info=None,
          *,mean_cache=None,threads=1,cache=None):
    complete = cache is not None and cache.properties is not None
    data = None if cache is None else cache.get(info,cancel)
    if data is None:
        data = _domain(mesh,pairs,media,shape,d,lower,samples,cancel,info,mean_cache,threads)
        if cache is not None and not complete:
            cache.put(info,data)
    elif complete:
        return data
    active,points,fills,flat,normal,external = data
    # Continuity of tangential E and normal D for a local laminate.
    # For A = eps or mu store averages over each cell of
    # chi - chi*n*n.T*chi/q, chi*n/q, 1/q, where q=n.T*A*n.
    # Empty volume is air. Adding the dyadic correction after summation
    # preserves a uniform medium even if the material is cut into pieces.
    chi = np.zeros((len(active),2,3,3),complex)
    vec = np.zeros((len(active),2,3),complex)
    inv = np.ones((len(active),2),complex)
    if external is not None:
        # Adjacent to PEC the electric field is sampled on the exterior
        # of the metal. Homogenize only that exterior and scale the
        # resulting polarization by its fraction of the entire cell.
        # Treating the conductor part as air biases normal polarization.
        inv[:] = external.ravel()[flat,None]
    for name,(cells,part,bounds) in fills.items():
        check(cancel)
        ix = np.searchsorted(flat,cells)
        spec = media[name]
        if not isinstance(spec,dict):
            raise ValueError("Specify volume properties in a dictionary")
        if 'table' in spec:
            spec = dict(zip(('eps','mu'),bulk(spec,ghz,root)))
        if not spec or set(spec)-{'eps','mu'}:
            raise ValueError("Volume properties must use eps, mu, or a bulk table")
        for i,key in enumerate(('eps','mu')):
            law = spec.get(key,1.)
            tensor = subcell.table(law,points[ix],d,bounds,info,name,key,cancel,root)
            if callable(law):
                tensor = subcell.probe(law,points[ix],d,bounds,ghz,root,info,name,key,cancel)
                if info is not None:
                    info['notes'].append(f"Callable {key} of {name} can hide features between probes. "
                                         "Use a table for narrow layers")
                    if np.all(tensor==np.eye(3)):
                        info['alerts'].append(f"Callable {key} of {name} equals air at all sampled points. "
                                              "Check for variation between cell centers")
            elif tensor is None:
                tensor = properties(law,points[ix],ghz,root,key)
            contrast = tensor-np.eye(3)
            n = normal[ix]
            a = np.einsum('nij,nj->ni',contrast,n)
            den = 1+np.einsum('ni,ni->n',n,a)
            u = (part/den)[:,None]*a
            vec[ix,i] += u
            inv[ix,i] += part*(1/den-1)
            chi[ix,i] += part[:,None,None]*contrast-u[:,:,None]*a[:,None,:]
    chi += vec[:,:,:,None]*vec[:,:,None,:]/inv[:,:,None,None]
    if external is not None:
        v = external.ravel()[flat]
        partial = v<1.-1.e-12
        if np.any(partial):
            # The slab correction is relative to the metal surface.
            # At a junction it can differ from the laminate normal.
            walls = mesh.triangles[np.array(['pec' in p for p in pairs])[mesh.block]]
            normal[partial] = normals(walls)[project(walls,points[partial])[1]]
            chi = _cut_contrast(chi,v,normal)
    if info is not None and not np.any(chi) and variable(media):
        info['alerts'].append("The spatial material has zero contrast at every resolved cell. "
                              "Check the input or whether a narrow feature lies between samples")
    if not np.any(chi[:,1]):
        chi = chi[:,:1]
    result = active,points,chi
    if complete:
        cache.put(info,result)
    return result


def _apply(tensor, x):
    return np.einsum('nsij,nsj->nsi',tensor,x.reshape(tensor.shape[:2]+(3,))).reshape(len(tensor),-1)


def _depths(mesh,pairs,media):
    """A global under-resolution check. 2V/S tends to the sheet thickness."""
    t = mesh.triangles
    areas = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    out = {}
    for name in media:
        sign = np.array([incidence_sign(pair,name) for pair in pairs])[mesh.block]
        if not np.any(sign):
            continue
        shell = np.concatenate([t[sign<0],t[sign>0,::-1]])
        out[name] = float(2.*signed_volume(shell)/areas[sign!=0].sum())
    return out


def _wavelength_index(mesh,pairs,media,depths,ghz,root,cancel,*,read_grids=False):
    """Conservative local wavenumber scale for known volume properties.

    Restrict the profile to its material's extent. A matrix norm on
    any linear segment is bounded by its values at the endpoints.
    Inspect NPZ grids only for automatic resolution, after the memory
    check. Do not call user code during a plan.
    """
    from .spatial import _constant,_gradient
    index = 1.
    unknown = []
    for name in depths:
        check(cancel)
        spec = media[name]
        if 'table' in spec:
            spec = dict(zip(('eps','mu'),bulk(spec,ghz,root)))
        norms = []
        bounds = None
        for key in ('eps','mu'):
            law = spec.get(key,1.)
            grid = isinstance(law,dict) and set(law)=={'grid'}
            if callable(law) or (grid and not read_grids):
                unknown.append(f"{name}.{key}")
                norms.append(1.)
                continue
            if grid or isinstance(law,dict) and 'axis' in law:
                if bounds is None:
                    selected = np.array([name in pair and pair[0]!=pair[1] for pair in pairs])
                    vertices = mesh.faces[selected[mesh.block]].ravel()
                    points = mesh.points[vertices]
                    bounds = np.array([points.min(0),points.max(0)])
                    del vertices,points
                if grid:
                    norms.append(law['grid'].norm_bound(bounds))
                    continue
                x,y = _gradient(law)
                for a in range(0,len(x),4096):
                    check(cancel)
                    subcell.validate(y[a:a+4096],key)
                axis = 'xyz'.index(law['axis'])
                tol = 64*np.finfo(float).eps*max(1.,abs(x[0]),abs(x[-1]))
                if bounds[1,axis]<x[0]-tol or bounds[0,axis]>x[-1]+tol:
                    raise ValueError(f"Spatial {key} grid does not overlap the material in meters")
                lo,hi = np.clip(bounds[:,axis],x[0],x[-1])
                ends = np.array([lo,hi])
                j = np.clip(x.searchsorted(ends),1,len(x)-1)
                w = ((ends-x[j-1])/(x[j]-x[j-1]))[:,None,None]
                edge = (1-w)*y[j-1]+w*y[j]
                value = float(np.max(np.linalg.norm(edge,2,axis=(1,2))))
                for a in range(j[0],j[1],4096):
                    check(cancel)
                    v = y[a:min(a+4096,j[1])]
                    value = max(value,float(np.max(np.linalg.norm(v,2,axis=(1,2)))))
            else:
                tensor = subcell.validate(_constant(law)[None],key)
                value = float(np.linalg.norm(tensor[0],2))
            norms.append(value)
        index = max(index,math.sqrt(norms[0])*math.sqrt(norms[1]))
    if not math.isfinite(index):
        raise ValueError("The internal wavelength is outside the supported numerical range")
    return index,unknown


def _fields(points, chi, kd, d, conv, r, pol, transmitter, tolerance, cancel, progress=None,
            conductor=None,info=None,*,starts=None):
    """Solve and check the polarization equation for each independent RHS."""
    k = kd/d
    n, count = len(points), chi.shape[1]*3
    pre = np.linalg.inv(np.eye(3)-conv.self_term*chi)
    last = None
    if info and 'last_product' in info:
        from .illumination import LastProduct
        last = LastProduct(n*count,info['last_product'])
    def matvec(u):
        check(cancel)
        x = u.reshape(n,count)
        field = conv.apply(x)
        if conductor is not None:
            field += conductor.feedback(conductor.load(x))
        y = (x-_apply(chi,field)).ravel()
        if last is not None:
            last.record(u,y)
        return y
    def precondition(u):
        return _apply(pre,u).ravel()
    size = n*count
    a = LinearOperator((size,size),matvec=matvec,dtype=complex)
    m = LinearOperator((size,size),matvec=precondition,dtype=complex)
    scheme = (info or {}).get('volume_iteration')
    if scheme is None:
        scheme,_ = recurrence.plan('gmres',conductor is not None,0,0,0)
    response = None
    independent = None
    if info and 'direction_basis' in info:
        from .illumination import Directions
        if conv.direction_source is not None:
            independent = conv.direction_source.reuse(r,pol,info['direction_basis'],cancel)
        if independent is None:
            # Drop the previous anchor before allocating a replacement.
            conv.direction_source = None
            independent = Directions.select(points,count==6,k,d,r,pol,tolerance,info,cancel)
        if independent is not None:
            independent.prepare_images(chi,conv,info['direction_basis']['image_limit'])
            r,pol = r[independent.order],pol[independent.order]
    def iterate(field,rhs,steps,history,carrier,look,j):
        nonlocal response
        norm_rhs = np.linalg.norm(rhs)
        residual = None
        target = tolerance
        if (independent is not None and look<independent.rank
                and info['direction_basis'].get('tighter_pivots')):
            target /= max(2.,2.*independent.stats['gain'])
        seed = None if independent is None else independent.guess(look,j,norm_rhs)
        source_stats = independent.stats if seed is not None else None
        if seed is None and history:
            from .volume_reuse import initial
            seed = initial(history,k,carrier,norm_rhs,info)
            source_stats = info['volume_prediction']
        attempts = [(scheme['first'],None),(scheme['backup'],None)]
        if seed is not None:
            if independent is not None:
                start_operator,relative = independent.test(look,j,a,seed,rhs,norm_rhs,target)
            else:
                from .illumination import first_product
                start_operator,relative = first_product(a,seed,rhs,norm_rhs,tolerance)
            if start_operator is None:
                info['prechecked'] = info.get('prechecked',0)+1
                return seed,relative
            if independent is not None and source_stats is independent.stats:
                source_stats['solves'] += 1
            attempts.insert(0,('gmres',seed))
        elif target<tolerance:
            # A request for a better pivot must never take the place
            # of the ordinary cold solve and its possible backup.
            attempts.insert(0,('gmres',None))
        for i,(method,x0) in enumerate(attempts):
            if method is None:
                break
            check(cancel)
            if i==1 and seed is not None:
                source_stats['cold_retries'] += 1
            elif i:
                key = 'gmres_fallbacks' if method=='gmres' else 'recurrence_fallbacks'
                scheme[key] += 1
            if method=='cocr':
                if response is None:
                    response = pre@chi
                u,reason = recurrence.cocr(field,chi,response,conv,_apply,norm_rhs,tolerance,steps,scheme)
                if scheme['first']=='gmres':
                    response = None
            else:
                restart = scheme['restart']
                tight = i==0 and target<tolerance
                params = {_GMRES_RELATIVE:target if tight else tolerance}
                if x0 is not None:
                    params['x0'] = x0
                op = a if x0 is None else start_operator
                if last is not None:
                    last.begin(tight)
                u,status = gmres(op,rhs,M=m,atol=0.,restart=restart,maxiter=300//restart,
                                 callback=steps.append,callback_type='pr_norm',**params)
                reason = 'GMRES failed to converge' if status else None
            image = last.take(u) if last is not None and method=='gmres' else None
            if u is not None:
                if image is None:
                    image = matvec(u)
                else:
                    check(cancel)
                residual = float(np.linalg.norm(image-rhs)/max(norm_rhs,1.e-100))
                if reason is None and np.isfinite(residual) and residual<=tolerance*1.05:
                    if method=='cocr':
                        scheme['recurrence_solved'] += 1
                    if independent is not None:
                        save = independent.destination(look,j)
                        if save is not None:
                            save[:] = image
                    return u,residual
                del image
                reason = reason or 'failed independent residual check'
            counts = scheme['reasons']
            counts[reason] = counts.get(reason,0)+1
            del u
        report = "" if residual is None else f" Last independent relative residual {residual:.3g}."
        raise ValueError("Polarization iteration failed to converge. "+", ".join(scheme['reasons'])+"."+report+
                         " For uniform regions, try the transmission surface solver.")
    send, polar = (r,pol) if transmitter is None else frame(*transmitter)
    result = np.zeros((len(r),2,2),complex)
    iterations, worst = [], 0.
    audit = info is not None and 'power_plan' in info and 'power_check' not in info
    captured = []
    def radiation(directions,receive,source,current):
        outgoing = np.exp(1j*k*(directions@points.T))
        factor = np.prod(np.sinc(kd*directions/(2*np.pi)),1)[:,None]
        if conductor is not None:
            outgoing *= factor
            conductor.replace_phase(outgoing,directions)
            amplitude = outgoing@source
        else:
            amplitude = (outgoing@source)*factor
        electric = amplitude[:,:3]
        if count==6:
            electric -= np.cross(directions,amplitude[:,3:])
        output = np.einsum('nai,ni->na',receive,electric)
        if conductor is not None:
            output += conductor.radiation(current,directions,receive)
        return output
    from .direct import Stats
    stats = Stats(progress=progress)
    for l,(direction,basis) in enumerate(zip(send,polar)):
        # Average the plane wave over a Cartesian cell, using NumPy's normalized sinc.
        carrier = np.exp(1j*k*(points@direction))
        phase = carrier*np.prod(np.sinc(kd*direction/(2*np.pi)))
        if conductor is not None:
            illumination = conductor.incidence(direction,basis)
            conductor.replace_phase(phase,direction)
        for j,e in enumerate(basis):
            check(cancel)
            incident = np.r_[e,np.cross(e,direction)][:count]
            field = phase[:,None]*incident
            if conductor is not None:
                field += conductor.feedback(illumination[:,j])
            rhs = _apply(chi,field).ravel()
            steps = []
            history = None if starts is None else starts.column(info,k,direction,e,(n,count))
            u,residual = iterate(field,rhs,steps,history,carrier,l,j)
            if independent is not None:
                independent.save(l,j,u)
            if history is not None:
                history.append((k,u.reshape(n,count)*carrier.conj()[:,None]))
            worst = max(worst,residual)
            iterations.append(len(steps))
            stats.notify('Solved volume excitations',len(iterations),len(send)*2)
            source = u.reshape(n,count)
            current = None if conductor is None else conductor.check(illumination[:,j]+conductor.load(source))
            if audit and l==0:
                captured.append((source,current))
            wanted = slice(l,l+1) if transmitter is None else slice(None)
            for start in range(0,len(r[wanted]),32):
                check(cancel)
                part = slice(start,start+32)
                directions = r[wanted][part]
                receive = pol[wanted][part]
                result[wanted, :, j][part] = radiation(directions,receive,source,current)
        if audit and l==0:
            from .power import evaluate
            def radiate(directions,receive):
                f = np.stack([radiation(directions,receive,*pair) for pair in captured],axis=2)
                return f*(k*k*d**3/(4*np.pi))
            evaluate(info['power_plan'],k,direction,basis,radiate,info,cancel)
            captured.clear()
    if independent is not None:
        result = result[independent.inverse]
        if independent.rank:
            conv.direction_source = independent
    result *= k*k*d**3/(4*np.pi)
    return result[:,[0,1,0,1],[0,1,1,0]], max(iterations), worst


def solve_volume(t, labels, names, blocks, materials, root, opts, freq, az, el, transmitter,
                 plan, progress, cancel, budget, compare, *, sweep=0, checkpoints=None,allow_prediction=True):
    if not isinstance(blocks,dict) or set(blocks)-set(names)-{'*'}:
        raise ValueError("Map every volume block to two explicitly named media")
    specs = [blocks.get(name,blocks.get('*')) for name in names]
    if any(isinstance(s,dict) and 'layers' in s for s in specs):
        if not all(isinstance(s,dict) for s in specs):
            raise ValueError("Specify both sides of every coating block")
        from .regions import coat
        t,labels,specs = coat(t,labels,specs,materials,weld=opts.weld_m,cancel=cancel,
                              miter_limit=opts.miter_limit)
    specs = [dict(s,minus='air',plus='air') if isinstance(s,dict) and set(s)=={'sheet'}
             else s for s in specs]
    for s in specs:
        if (not isinstance(s,dict) or set(s)-{'sheet','impedance'}!={'minus','plus'} or
                'sheet' in s and 'impedance' in s):
            raise ValueError("Volume boundaries need named plus and minus media and at most one surface law")
        if 'impedance' in s and 'pec' not in (s['minus'],s['plus']):
            raise ValueError("An opaque impedance needs PEC on one side. Use a sheet between media")
        if 'sheet' in s and 'pec' in (s['minus'],s['plus']):
            raise ValueError("A sheet needs two propagation media. Use impedance on a PEC wall")
    if set(materials)&{'air','pec'} or not materials:
        raise ValueError("Define at least one volume material. air and pec are reserved")
    pairs = sides(specs)
    for pair in pairs:
        if any(v not in ('air','pec') and v not in materials for v in pair):
            raise ValueError("FFT volume currents need a definition for every named material")
        if pair==('pec','pec'):
            raise ValueError("An interface inside the conductor is not an exposed surface")
    representative = {'air':'air','pec':'pec'}
    distinct,seen = {},{}
    for name,spec in materials.items():
        representative[name] = seen.setdefault(medium_key(spec),name)
        if representative[name]==name:
            distinct[name] = spec
    pairs = [(representative[a],representative[b]) for a,b in pairs]
    keep = np.array([a!=b or 'sheet' in s for (a,b),s in zip(pairs,specs)])[labels]
    if not keep.any():
        raise ValueError("Volume discretization needs at least one boundary against air")
    used, ids = np.unique(labels[keep],return_inverse=True)
    pairs = [pairs[i] for i in used]
    active_specs = [dict(specs[i],minus=a,plus=b) for i,(a,b) in zip(used,pairs)]
    loaded = any('impedance' in s or 'sheet' in s for s in active_specs)
    try:
        mesh, junction = prepare_regions(t[keep], ids.ravel(),active_specs,weld=opts.weld_m,cancel=cancel)
    except ValueError:
        if loaded or not all(b=='air' for a,b in pairs):
            raise
        from .regions import material_contacts
        mesh,junction,active_specs = material_contacts(t[keep],ids.ravel(),active_specs,opts.weld_m,cancel)
        pairs = sides(active_specs)
    shield = None
    if loaded:
        from .shield import reduce_closed
        shield = reduce_closed(mesh,active_specs,freq,root,cancel)
        if shield is not None:
            from .regions import orient_regions
            mesh,active_specs = shield
            pairs = sides(active_specs)
            loaded = any('impedance' in s or 'sheet' in s for s in active_specs)
            if all(a in ('pec','air') and b=='air' for a,b in pairs):
                # Every bulk region is shielded. Reuse the ordinary
                # surface solver so there is no spurious internal solve.
                from .solver import solve
                tags = tuple(str(j) for j in range(len(active_specs)))
                surface = (mesh.triangles,mesh.block,tags)
                setting = replace(opts,volume_cells=None,volume_extrapolate=None)
                from .materials import source_laws
                if checkpoints is not None:
                    checkpoints.check()
                result = solve(surface,freq,az,el,blocks=dict(zip(tags,source_laws(active_specs))),root=root,
                               options=setting,transmitter=transmitter,plan=plan,progress=progress,
                               cancel=cancel,resume_dir=checkpoints.folder if checkpoints else None)
                for info in (result if plan else result.diagnostics):
                    info['notes'].append(mesh.notes[-1])
                    info['notes'].append("Every volume region is shielded. Used the exterior surface solver")
                    info['shielded_bulk'] = True
                return result
            junction = orient_regions(mesh,pairs,cancel)
    hybrid = loaded or any('pec' in p for p in pairs)
    can_fold = (opts.symmetry and not hybrid and transmitter is None and
                len(az)*len(el)>1 and not (opts.verify or opts.strict))
    if not any(v in distinct for a,b in pairs if a!=b for v in (a,b)):
        raise ValueError("Volume discretization needs a bulk material boundary. Use the metal surface solver")
    r, pol = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
    diagnostics = []
    result = None if plan else np.empty((len(az),len(el),len(freq),4),complex)
    changes = difference = None
    domain = mesh.points
    if hybrid:
        # A distant isolated conductor needs no empty FFT cells. Bound
        # the polarization domain by the bulk interfaces alone.
        involved = np.array([a!=b and (a in distinct or b in distinct) for a,b in pairs])[mesh.block]
        domain = mesh.triangles[involved].reshape(-1,3)
    extent = np.ptp(domain,axis=0)
    center = (domain.min(0)+domain.max(0))/2
    depths = _depths(mesh,pairs,distinct)
    mean_cache = {}
    from .volume_reuse import Cells,Starts
    cache = Cells() if not hybrid and len(freq)>1 else None
    starts = None
    if (not hybrid and allow_prediction and checkpoints is None and len(freq)>=4
            and opts.volume_prediction and not (opts.verify or opts.strict)
            and (np.all(np.diff(freq)>0.) or np.all(np.diff(freq)<0.))):
        starts = Starts(freq,2 if transmitter is not None else 2*len(r))
    thin = min(depths,key=depths.get)
    if depths[thin]<=0:
        raise ValueError(f"No enclosed positive volume for material {thin!r}")
    tighter_grids = set()
    for i,ghz in enumerate(freq):
        check(cancel)
        if checkpoints is not None:
            restored = checkpoints.read(i)
            if restored is not None:
                diagnostics.append(restored[0])
                result[:,:,i:i+1] = restored[1]
                if restored[2] is not None:
                    if changes is None:
                        changes = np.zeros(result.shape,np.float32)
                        difference = np.zeros_like(result)
                    changes[:,:,i:i+1] = restored[2]
                    difference[:,:,i:i+1] = restored[3]
                del restored
                continue
        records, fields = [], []
        k = 2*np.pi*ghz*1e9/C0
        wall = None
        base = opts.volume_cells if opts.volume_cells is not None else {'survey':10,'standard':16,'fine':24}[opts.quality]
        if type(base) is not int or not 4<=base<=1024:
            raise ValueError("volume_cells must be an integer from 4 through 1024")
        index_est,unknown = _wavelength_index(mesh,pairs,distinct,depths,ghz,root,cancel,
                                            read_grids=opts.volume_cells is None)
        target = {'survey':12,'standard':24,'fine':32}[opts.quality]
        waves = float(extent.max())*float(k)/(2*math.pi)
        needed = max(base,12*waves)
        automatic = opts.volume_cells is None
        # A nearest facet can break the symmetry of a small body's
        # static polarization. Only one material against air has a
        # single interface traceable from the total fill fraction.
        # Keep the usual rule when the internal wavelength is unknown.
        compact = (not hybrid and len(depths)==1 and not unknown and
                   float(extent.max())*k*index_est<=.5)
        static = None
        if compact:
            from . import mean_field
            static = mean_field.plan(distinct[thin],ghz,root,len(mesh.faces),opts.quality)
        depth_target = {'survey':2,'standard':4,'fine':6}[opts.quality] if compact else 1
        if automatic:
            needed = max(needed,depth_target*float(extent.max())/depths[thin],target*index_est*waves)
        if not math.isfinite(needed) or needed>2**29:
            raise ValueError("Volume grid needs too many cells. Check units, frequency and thickness")
        base = math.ceil(needed)
        project_grid = opts.volume_extrapolate
        if project_grid is None:
            project_grid = opts.volume_cells is None and opts.quality!='survey' and not hybrid
        repeats = [base,math.ceil(base*1.6)] if project_grid or opts.verify or opts.strict else [base]
        def make_wall(choice,d):
            from .hybrid import skin
            props = dict(specs=active_specs,root=root,ghz=ghz) if loaded else {}
            return skin(mesh,pairs,k,choice,cancel,cell=d,**props)
        pending = []
        for cells in repeats:
            start = perf_counter()
            d = extent.max()/cells
            choice = opts
            if hybrid and (wall is None or opts.verify or opts.strict):
                if cells!=base:
                    spacing,grading,minimum = opts.settings()
                    choice = replace(opts,spacing=max(.01,spacing*.77),grading=max(.15,grading*.9),
                                     minimum=min(300000,int(1.6*minimum)),quality='fine')
                wall = make_wall(choice,d)
            shape = tuple(int(np.ceil(x/d-1e-10)) for x in extent)
            if min(shape)<3:
                raise ValueError("Too few cells across the thin direction. Increase volume_cells")
            if depths[thin]<.5*d:
                raise ValueError(f"Material {thin!r} has a mean thickness below half a volume cell. "
                                 "Increase volume_cells or use homogeneous transmission surfaces")
            embedding = tuple(next_fast_len(2*n-1) for n in shape)
            padded = math.prod(embedding)
            octants = math.prod(n//2+1 for n in embedding)
            if padded>=2**31:
                raise ValueError("Padded Fourier grid exceeds the native index limit. Reduce the volume grid")
            magnetic = any('mu' in item or 'table' in item for item in distinct.values())
            kernel_bytes = 16*(9 if magnetic else 6)*octants
            # Allow two six-component work arrays and two extra planes
            # on the padded grid. A one-axis reflection fits this space.
            mem = sweep+int(120e6+16*(padded*14+math.prod(shape)*300))+kernel_bytes
            if can_fold:
                mem += 768*len(r)
            illuminations = len(r) if transmitter is None else 1
            sampling = None
            if (opts.angular_interpolation and transmitter is None and
                    not (opts.strict or opts.verify)):
                from .cuts import make
                half = .5*np.asarray(shape)*d
                bounds = np.array([center-half,center+half])
                if hybrid:
                    bounds = np.concatenate([bounds,wall.mesh.points])
                sampling = make(az,el,bounds,k,aligned=can_fold)
                if sampling is not None:
                    mem += 16*4*len(r)*12+16*256*sampling.count
                    illuminations = sampling.cost
            step = .00065+padded*math.log2(padded)*1.45e-8
            nominal = recurrence.predicted_steps(waves,index_est)
            seconds = 1.+2*illuminations*nominal*step*(1.85 if magnetic else 1.)
            if hybrid:
                extra,time = wall.plan(math.prod(shape),magnetic,illuminations,opts)
                mem += extra
                seconds += time
            power_plan = None
            if opts.power_check:
                from .power import plan as power_grid
                half = .5*np.asarray(shape)*d
                bounds = np.array([center-half,center+half])
                if hybrid:
                    bounds = np.concatenate([bounds,wall.mesh.points])
                power_plan = power_grid(k,np.ptp(bounds,axis=0),opts.power_check,math.prod(shape),volume=True)
                mem += power_plan['workspace_bytes']
                seconds += power_plan['samples']*math.prod(shape)*1.2e-7
                if hybrid:
                    seconds += power_plan['samples']*wall.current.shape[1]*3.8e-7*4/min(opts.threads,4)
            if static:
                extra,charge_seconds = mean_field.estimate(static,opts.threads,padded)
                mem += extra
                seconds += charge_seconds
            scheme,mem = recurrence.plan(opts.volume_iteration,hybrid,math.prod(shape),mem,budget)
            info = dict(ghz=float(ghz),method='hybrid' if hybrid else 'volume',cell_m=d,shape=shape,estimated_bytes=mem,
                        estimated_seconds=seconds, budget_bytes=budget, sweep_bytes=sweep, alerts=[], notes=[])
            info['volume_iteration'] = scheme
            scheme['estimated_steps'] = nominal
            if nominal>20 or unknown:
                info['notes'].append(f"Time estimate assumes {nominal} steps per polarization. "
                                     "Material contrast, resonances or retries can change this")
            if scheme['saved_bytes']:
                info['notes'].append("Compact polarization iteration. Extra iterations may increase the solve time")
            info.update(fft_shape=embedding,estimated_spectrum_bytes=kernel_bytes)
            info['volume_resolution'] = dict(automatic=automatic,base_cells=base,
                index=index_est,unresolved=unknown,requested_ppw=target if automatic else None,
                interface_normal='fraction_gradient' if compact else 'nearest_facet',
                depth_target=depth_target if automatic else None)
            if compact:
                info['notes'].append("Single material at small electrical size. "
                                     "Interface directions from centered cell fractions")
            if static:
                info['static_mean'] = static.copy()
                if not static['enabled']:
                    info['alerts'].append("Too many input triangles for the static surface correction. "
                                          "Weak returns may be dominated by the cell approximation")
                if static['contrast']<1.e-9:
                    info['alerts'].append("Near-zero volume contrast. Higher-order terms can be below roundoff")
            if unknown:
                info['notes'].append("Wavelength planning omits callable and NPZ properties. "
                                     "Check the sampled resolution after solving")
            if power_plan is not None:
                info['power_plan'] = power_plan
            if shield is not None:
                info['notes'].extend(mesh.notes)
            info['mean_thickness_cells'] = {name:float(h/d) for name,h in depths.items()}
            if depths[thin]<1.5*d:
                info['alerts'].append(f"Material {thin!r} has fewer than 1.5 cells per mean thickness")
            if hybrid:
                info['surface_dof'] = wall.current.shape[1]
                info['surface_spacing_m'] = wall.spacing
                info['cut_cell_order'] = wall.order
                info['notes'].append("Experimental volume and conductor coupling")
                if not (opts.verify or opts.strict):
                    info['alerts'].append("Check the surface and volume discretizations with verify")
                if loaded:
                    info['surface_law'] = wall.law
                    info['notes'].append("Reciprocal surface system with interior constraints on closed skins only")
                    info['alerts'].append("Experimental sheet or impedance coupling. Check cells near the surface law")
                    if wall.law['reactive']:
                        info['alerts'].append("Reactive surface waves need a check on a finer surface and volume grid")
                    if wall.law['matched']:
                        info['alerts'].append("Nearly matched wall impedance. Inspect the weak scattered field")
                    if wall.law['maximum_relative_deviation']>.25:
                        info['alerts'].append("Large variation of the surface law within a panel")
                else:
                    info['notes'].append("Dense reciprocal electric conductor system with automatic interior constraints")
            records.append(info)
            if can_fold:
                info['notes'].append("Time estimate precedes checks for volume look symmetries")
            if sampling is not None:
                info['angular_plan'] = dict(requested=len(r),estimated_looks=illuminations,
                    fallback_looks=len(r)+sampling.count*len(sampling.fixed))
                info['notes'].append("Time estimate assumes the angular holdout and Fourier tail pass")
            if mem>budget and not plan:
                raise ValueError(f"FFT and sweep workspace need approximately {mem/1e9:.2f} GB, "
                                 f"over the memory budget of {budget/1e9:.2f} GB")
            pending.append([wall,choice,d,shape,info,sampling,perf_counter()-start])
        if cache is not None:
            cache.plan(distinct,records,budget)
        if starts is not None:
            starts.plan(records,budget)
        if (opts.volume_basis and transmitter is None and not hybrid and checkpoints is None
                and allow_prediction and not (opts.strict or opts.verify or opts.power_check)):
            from .illumination import plan as direction_plan,plan_last
            for info in records:
                direction_plan(info,k,len(r),budget,images=opts.volume_images)
                if opts.volume_images:
                    plan_last(info,budget)
        previous_tight,tighter_grids = tighter_grids,set()
        for info in records:
            mem,seconds = info['estimated_bytes'],info['estimated_seconds']
            if progress:
                progress(f"{ghz:g} GHz, volume grid {info['shape']}. Estimated {mem/1e9:.2f} GB and {seconds:.1f} s.")
            if mem>budget:
                message = (f"FFT and sweep workspace need approximately {mem/1e9:.2f} GB, "
                           f"over the memory budget of {budget/1e9:.2f} GB")
                info['alerts'].append(message)
                if progress:
                    progress(f"Warning at {ghz:g} GHz. {message}")
        # Both FFT and conductor budgets must pass before the first
        # cell classification, convolution kernel or factorization.
        if hybrid and len(pending)==2 and pending[0][0] is not pending[1][0]:
            from .forecast import retain_next
            if not retain_next(records[0],pending[1][0],progress):
                pending[1][0] = None
        wall = None
        if plan:
            pending.clear()
            diagnostics.extend(records)
            continue
        while pending:
            check(cancel)
            start = perf_counter()
            wall,choice,d,shape,info,sampling,preparation = pending.pop(0)
            if hybrid and wall is None:
                wall = make_wall(choice,d)
            lower = center-.5*d*np.array(shape)
            extra = dict(mean_cache=mean_cache,threads=opts.threads) if static else {}
            if 'volume_reuse' in info:
                extra['cache'] = cache
            active,points,chi = _grid(mesh,pairs,distinct,ghz,root,shape,d,lower,4,cancel,info,**extra)
            principal = np.max(np.linalg.norm(chi+np.eye(3),ord=2,axis=(2,3)),axis=0)
            index = np.sqrt(np.prod(principal))
            ppw = 2*np.pi/(k*d*index)
            info['volume_resolution'].update(sampled_index=float(index),cells_per_wavelength=float(ppw))
            if ppw<7.:
                raise ValueError(f"Only {ppw:.2f} cells per internal wavelength. Increase volume_cells")
            if loaded:
                from .sheet_cells import check_contrast
                check_contrast(wall.law,index)
            if junction:
                info['alerts'].append("Mixed cells near material junctions have approximate interface normals")
            if ppw<12:
                info['alerts'].append("Fewer than twelve cells per internal wavelength")
            elif automatic and ppw<target*(1.-1.e-10):
                info['alerts'].append(f"Sampled properties give {ppw:.2f} cells per internal wavelength, "
                                      f"below the target of {target}. Increase volume_cells")
            if index>2:
                info['alerts'].append("High-contrast volume model requires a convergence check")
            conductor = None
            if hybrid:
                from .hybrid import Coupled
                conductor = Coupled(wall,points,d,chi.shape[1]*3,choice,info,cancel)
            conv = Convolution(shape,k*d,active,chi.shape[1]==2,cancel)
            if ('direction_basis' in info and 'volume_prediction' in info
                    and 'last_product' in info):
                grid_key = (tuple(shape),float(d),int(chi.shape[1]))
                info['direction_basis']['tighter_pivots'] = grid_key in previous_tight
            update = None
            if info.get('static_mean',{}).get('applied'):
                update = np.asarray(info['static_mean']['per_cell'])
                conv.mean_update = update
            info['spectrum_bytes'] = conv.spectrum.nbytes
            group = None
            if can_fold:
                from .grid_symmetry import detect,fields as reduce_looks
                group,error = detect(shape,active,chi,cancel,mean_update=update)
                info['volume_symmetry'] = dict(order=len(group),tensor_error=error,batches=[])
            tolerance = 2.e-7 if sampling is None else 2.e-8
            if static:
                tolerance = min(tolerance,static['tolerance'])
            def batch(directions,polarization):
                startup = dict(starts=starts) if 'volume_prediction' in info else {}
                return _fields(points,chi,k*d,d,conv,directions,polarization,transmitter,
                               tolerance,cancel,progress,conductor,info,**startup)
            def direct(directions,polarization):
                if 'direction_basis' not in info:
                    return batch(directions,polarization)
                from .illumination import partition
                limit = info['direction_basis']['direction_limit']
                return partition(batch,directions,polarization,limit,cancel)
            def execute(directions,polarization):
                if group is None or len(group)==1:
                    return direct(directions,polarization)
                return reduce_looks(group,center,k,directions,polarization,direct,tolerance,
                                    info['volume_symmetry']['batches'],cancel)
            if sampling is None:
                f,it,res = execute(r,pol)
            else:
                from .cuts import sample
                logs = []
                def evaluate(directions,polarization):
                    values,steps,err = execute(directions,polarization)
                    logs.append((steps,err))
                    return values
                f,info['angular'] = sample(sampling,evaluate,cancel)
                it,res = map(max,zip(*logs))
                del evaluate
            if 'tighter_pivots' in info.get('direction_basis',{}):
                from .illumination import tighten_after
                if info['direction_basis']['tighter_pivots'] or tighten_after(info):
                    tighter_grids.add(grid_key)
            if can_fold:
                batches = info['volume_symmetry']['batches']
                solved = sum(b['solved'] for b in batches)
                info['independent_looks'] = solved or info.get('angular',{}).get('evaluated_looks',len(r))
                if any(b['fallback'] for b in batches):
                    info['notes'].append("A symmetry check failed. Solved those directions without folding")
            del execute,direct,batch
            fields.append(f)
            info.update(dof=3*len(active)*chi.shape[1],max_iterations=it,relative_residual=res,
                        seconds=preparation+perf_counter()-start)
            if info['volume_iteration']['reasons']:
                info['notes'].append("Retried polarization iteration after "+
                                     ", ".join(info['volume_iteration']['reasons']))
            if conductor is not None:
                conductor.report()
                info['volume_dof'] = info['dof']
                info['dof'] += info['surface_dof']
            del conv, chi, active, points, conductor, wall
        info = records[-1]
        if len(fields)>1:
            if changes is None:
                changes = np.zeros(result.shape,np.float32)
                difference = np.zeros_like(result)
            info['coarser'] = records[0]
            change = compare(fields[-1],fields[0],info,out=difference[:,:,i],
                             axes=(az,el),progress=progress)
            changes[:,:,i] = change.reshape(len(az),len(el),4)
            if project_grid:
                # A cut-cell boundary has a leading O(d) shape error. This
                # acceleration is heuristic. Report changes before applying it.
                scale = repeats[0]/(repeats[1]-repeats[0])
                correction = scale*(fields[-1]-fields[0])
                if abs(correction).max()>.5*max(abs(fields[-1]).max(),1.e-100):
                    info['alerts'].append("Volume extrapolation rejected. Correction exceeds half the refined peak")
                else:
                    fields[-1] += correction
                    info['notes'].append("Used linear extrapolation in volume cell width")
                    info['extrapolation_scale'] = scale
                    from .refinement import inherit_alerts
                    inherit_alerts(info)
                    if opts.power_check:
                        info['notes'].append("Power checks refer to the direct grids before extrapolation")
        else:
            info['alerts'].append("Experimental volume discretization. Check by increasing volume_cells")
        if transmitter is not None and static:
            material = distinct[thin]
            if 'table' in material or not any(isinstance(x,dict) for x in material.values()):
                from .transparent import polarization_nulls
                law = bulk(material,ghz,root)
                dark = polarization_nulls([law],r,pol,frame(*transmitter),fields[-1],cancel)
                info['static_mean']['first_order_nulls'] = dark
                if dark['above_numerical_floor']:
                    info['notes'].append("Some bistatic samples have zero first-order scattering. "
                                         "Check their dependence on faceting and higher-order fields")
        if transmitter is None:
            f = fields[-1]
            mismatch = float(abs(f[:,2]-f[:,3]).max()/max(abs(f).max(),1.e-100))
            info['reciprocity_relative_peak'] = mismatch
            if mismatch>.003:
                info['alerts'].append("Cross-polar reciprocity mismatch exceeds 0.3% of peak")
        if opts.strict and info['alerts']:
            raise ValueError("Volume verification failed. "+' '.join(info['alerts']))
        if progress:
            for warning in info['alerts']:
                progress(f"Warning at {ghz:g} GHz. {warning}")
        result[:,:,i] = fields[-1].reshape(len(az),len(el),4)
        diagnostics.append(info)
        if checkpoints is not None:
            checkpoints.save(i,info,result,changes,difference)
    if checkpoints is not None:
        checkpoints.check()
    check(cancel)
    if len({(d['volume_resolution']['interface_normal'],
             d.get('static_mean',{}).get('enabled',False)) for d in diagnostics})>1:
        message = ("The volume interface rule changes across the sweep. "
                   "Check for artificial steps by increasing volume_cells")
        for info in diagnostics:
            info['alerts'].append(message)
        if progress:
            progress("Warning. "+message)
        if opts.strict and not plan:
            raise ValueError("Volume verification failed. "+message)
    return diagnostics if plan else Result(az,el,freq,result,diagnostics,transmitter,changes,difference)
