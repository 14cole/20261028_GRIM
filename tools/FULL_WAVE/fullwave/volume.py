"""Free-space volume integral equation for spatially varying reciprocal media.

Cell-centered electric and magnetic polarization, exact static cuboid
source integration and zero-padded FFT convolution. Distances are meters.
"""
from __future__ import annotations

from itertools import product
import math
from time import perf_counter
from pathlib import Path

import numpy as np
from scipy.fft import fftn, ifftn, next_fast_len
from scipy.interpolate import RegularGridInterpolator
from scipy.sparse.linalg import LinearOperator, gmres

from .files import frame, Result
from .materials import C0, bulk, value
from .native import project
from .regions import incidence_sign, prepare_regions, sides
from .topology import check, normals, norm, signed_volume


def variable(materials):
    """Detect nonuniform property models. Also allow explicit volume tests."""
    for spec in materials.values():
        if isinstance(spec, dict) and any(callable(v) or isinstance(v, dict) for v in spec.values()):
            return True
    return False


def _constant(spec):
    if isinstance(spec, dict) and set(spec)=={'diagonal'}:
        if len(spec['diagonal'])!=3:
            raise ValueError("Use three principal values for a diagonal tensor")
        return np.diag([value(x) for x in spec['diagonal']])
    if isinstance(spec, dict) and set(spec)=={'tensor'}:
        data = spec['tensor']
        if len(data)!=3 or any(len(row)!=3 for row in data):
            raise ValueError("Use three rows of three entries for a material tensor")
        return np.array([[value(x) for x in row] for row in data])
    return value(spec)*np.eye(3)


def properties(spec, points, ghz, root, key):
    if callable(spec):
        a = np.asarray(spec(points.copy(), float(ghz)), complex)
    elif isinstance(spec, dict) and set(spec)=={'axis', 'at_m', 'values'}:
        if spec['axis'] not in ('x', 'y', 'z'):
            raise ValueError("Material gradient axis must be x, y or z")
        axis = 'xyz'.index(spec['axis'])
        x = np.array(spec['at_m'],float)
        data = np.array([_constant(v) for v in spec['values']])
        if x.ndim!=1 or len(x)!=len(data) or len(x)<2 or not np.isfinite(x).all() or not np.all(np.diff(x)>0):
            raise ValueError("Specify strictly increasing property coordinates in meters")
        a = RegularGridInterpolator((x,), data)(points[:, axis:axis+1])
    elif isinstance(spec, dict) and set(spec)=={'grid'}:
        with np.load(Path(root)/spec['grid'], allow_pickle=False) as grid:
            axes = tuple(grid[name] for name in ('x_m', 'y_m', 'z_m'))
            a = RegularGridInterpolator(axes, grid[key])(points)
    else:
        a = _constant(spec)
    if a.shape==(len(points),):
        a = a[:,None,None]*np.eye(3)
    if a.shape==():
        a = a*np.eye(3)
    if a.shape==(3,3):
        a = np.broadcast_to(a, (len(points),3,3))
    if a.shape!=(len(points),3,3) or not np.isfinite(a).all():
        raise ValueError("Supply a finite scalar or a 3 by 3 tensor per occupied cell")
    if not np.allclose(a, a.transpose(0,2,1), atol=1e-12, rtol=1e-12):
        raise ValueError("The volume method requires reciprocal symmetric material tensors")
    if np.max(np.linalg.eigvalsh(a.imag))>1e-12:
        raise ValueError("Active tensor. Imaginary part must be negative semidefinite")
    if np.min(np.linalg.eigvalsh(a.real))<=0:
        raise ValueError("The volume method requires positive real principal values")
    if np.max(np.linalg.norm(a-np.eye(3),ord=2,axis=(1,2)))>8.:
        raise ValueError("Volume contrast is too high for the polarization iteration")
    return np.asarray(a)


def fraction(t, shape, lower, cell, samples, cancel=None):
    """Column integration. Subsample transverse area and integrate height exactly."""
    nx, ny, nz = shape
    flux = np.zeros((nx,ny,nz+1))
    triangles = (t-lower)/cell
    for i, (a,b,c) in enumerate(triangles):
        if i%1024==0:
            check(cancel)
        u,v = b-a,c-a
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det)<1.e-18:
            continue
        lo = np.maximum(0,np.floor(np.minimum(np.minimum(a,b),c)[:2]*samples).astype(int))
        hi = np.minimum(np.array([nx,ny])*samples,np.ceil(np.maximum(np.maximum(a,b),c)[:2]*samples).astype(int))
        ix,iy = np.mgrid[lo[0]:hi[0],lo[1]:hi[1]]
        # A common infinitesimal transverse shift breaks ties at shared CAD edges.
        dx = (ix+.5+1.731e-8)/samples-a[0]
        dy = (iy+.5+2.891e-8)/samples-a[1]
        s = (dx*v[1]-dy*v[0])/det
        q = (dy*u[0]-dx*u[1])/det
        keep = (s>=0)&(q>=0)&(s+q<1)
        if not keep.any():
            continue
        height = np.clip(a[2]+s[keep]*u[2]+q[keep]*v[2],0.,nz)
        k = np.minimum(height.astype(int),nz-1)
        frac = height-k
        x,y = ix[keep]//samples,iy[keep]//samples
        w = np.sign(det)/samples**2
        np.add.at(flux,(x,y,k),w*(1-frac))
        np.add.at(flux,(x,y,k+1),w*frac)
    result = np.cumsum(flux[:,:,::-1],axis=2)[:,:,::-1][:,:,1:]
    if result.min() < -1e-6 or result.max() > 1+1e-6:
        raise ValueError("Inconsistent material fill. Check region orientation and overlapping solids")
    return np.clip(result,0.,1.)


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
        self.components = 6 if magnetic else 3
        self.index = tuple(np.asarray(active).T)
        coords = [np.rint(np.fft.fftfreq(s)*s) for s in self.shape]
        n = math.prod(self.shape)
        self.spectrum = np.empty((9 if magnetic else 6,n),complex)
        for start in range(0, n, 50000):
            check(cancel)
            end = min(n, start+50000)
            indices = np.unravel_index(np.arange(start,end),self.shape)
            x = np.column_stack([c[index] for c,index in zip(coords,indices)])
            t,c = kernel(x,kd)
            if start==0:
                self.self_term = t[0,0,0]
            spec = self.spectrum[:,start:end]
            spec[:6] = t[:,(0,1,2,0,1,2),(0,1,2,1,2,0)].T
            if magnetic:
                spec[6:] = c.T
        a = self.spectrum.reshape((-1,*self.shape))
        self.spectrum = fftn(a,axes=(1,2,3),overwrite_x=True)

    def apply(self, u):
        data = np.zeros((self.components,*self.shape),complex)
        data[(slice(None),*self.index)] = u.T
        freq = fftn(data,axes=(1,2,3),overwrite_x=True)
        out = np.empty_like(freq)
        s = self.spectrum
        for base in range(0,self.components,3):
            for i in range(3):
                j,k = (i+1)%3,(i+2)%3
                a = s[i]*freq[base+i]+s[3+i]*freq[base+j]+s[3+k]*freq[base+k]
                if self.components==6:
                    a += (1 if base==0 else -1)*(s[6+j]*freq[3-base+k]-s[6+k]*freq[3-base+j])
                out[base+i] = a
        out = ifftn(out,axes=(1,2,3),overwrite_x=True)
        return out[(slice(None),*self.index)].T


def _grid(mesh, pairs, media, ghz, root, shape, d, lower, samples, cancel):
    fills = {}
    combined = np.zeros(shape)
    t = mesh.triangles
    for name in media:
        sign = np.array([incidence_sign(pair,name) for pair in pairs])[mesh.block]
        if not sign.any():
            continue
        skin = np.concatenate([t[sign<0], t[sign>0,::-1]])
        exact = signed_volume(skin)
        for factor in (1, 2, 4):
            f = fraction(skin, shape, lower, d, samples*factor, cancel)
            if exact>0 and abs(f.sum()*d**3-exact)<=.025*exact:
                break
        else:
            raise ValueError(f"Grid does not resolve volume of {name}. Increase volume_cells")
        combined += f
        mask = f.ravel()>1.e-10
        fills[name] = np.flatnonzero(mask), f.ravel()[mask]
    if combined.max()>1.000001:
        raise ValueError("Volume regions overlap. Split the interfaces")
    flat = np.flatnonzero(combined>1.e-10)
    if not len(flat):
        raise ValueError("No material cells were resolved")
    active = np.column_stack(np.unravel_index(flat,shape))
    points = lower+(active+.5)*d
    normal = normals(t)[project(t,points)[1]]
    # Continuity of tangential E and normal D for a local laminate.
    # For A = eps or mu store averages over each cell of
    # chi - chi*n*n.T*chi/q, chi*n/q, 1/q, where q=n.T*A*n.
    # Empty volume is air. Adding the dyadic correction after summation
    # preserves a uniform medium even if the material is cut into pieces.
    chi = np.zeros((len(active),2,3,3),complex)
    vec = np.zeros((len(active),2,3),complex)
    inv = np.ones((len(active),2),complex)
    for name,(cells,part) in fills.items():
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
            tensor = properties(spec.get(key,1.),points[ix],ghz,root,key)
            contrast = tensor-np.eye(3)
            n = normal[ix]
            a = np.einsum('nij,nj->ni',contrast,n)
            den = 1+np.einsum('ni,ni->n',n,a)
            u = (part/den)[:,None]*a
            vec[ix,i] += u
            inv[ix,i] += part*(1/den-1)
            chi[ix,i] += part[:,None,None]*contrast-u[:,:,None]*a[:,None,:]
    chi += vec[:,:,:,None]*vec[:,:,None,:]/inv[:,:,None,None]
    if not np.any(chi[:,1]):
        chi = chi[:,:1]
    return active,points,chi


def _apply(tensor, x):
    return np.einsum('nsij,nsj->nsi',tensor,x.reshape(tensor.shape[:2]+(3,))).reshape(len(tensor),-1)


def _fields(points, chi, kd, d, conv, r, pol, transmitter, tolerance, cancel, progress=None):
    """Left-preconditioned volume-polarization solve for each independent RHS."""
    k = kd/d
    n, count = len(points), chi.shape[1]*3
    pre = np.linalg.inv(np.eye(3)-conv.self_term*chi)
    def matvec(u):
        check(cancel)
        x = u.reshape(n,count)
        return (x-_apply(chi,conv.apply(x))).ravel()
    def precondition(u):
        return _apply(pre,u).ravel()
    size = n*count
    a = LinearOperator((size,size),matvec=matvec,dtype=complex)
    m = LinearOperator((size,size),matvec=precondition,dtype=complex)
    send, polar = (r,pol) if transmitter is None else frame(*transmitter)
    result = np.zeros((len(r),2,2),complex)
    iterations, worst = [], 0.
    from .direct import Stats
    stats = Stats(progress=progress)
    for l,(direction,basis) in enumerate(zip(send,polar)):
        # Average the plane wave over a Cartesian cell, using NumPy's normalized sinc.
        phase = np.exp(1j*k*(points@direction))*np.prod(np.sinc(kd*direction/(2*np.pi)))
        for j,e in enumerate(basis):
            check(cancel)
            incident = np.r_[e,np.cross(e,direction)][:count]
            rhs = _apply(chi,phase[:,None]*incident).ravel()
            steps = []
            u, status = gmres(a, rhs, M=m, rtol=tolerance, atol=0., restart=30,
                              maxiter=10, callback=steps.append, callback_type='pr_norm')
            residual = float(np.linalg.norm(matvec(u)-rhs)/max(np.linalg.norm(rhs),1.e-100))
            if status or not np.isfinite(residual) or residual>tolerance*1.05:
                raise ValueError(f"Polarization iteration failed to converge. Relative residual {residual:.3g}")
            worst = max(worst,residual)
            iterations.append(len(steps))
            stats.notify('Solved volume excitations',len(iterations),len(send)*2)
            source = u.reshape(n,count)
            wanted = slice(l,l+1) if transmitter is None else slice(None)
            for start in range(0,len(r[wanted]),32):
                check(cancel)
                part = slice(start,start+32)
                directions = r[wanted][part]
                receive = pol[wanted][part]
                outgoing = np.exp(1j*k*(directions@points.T))
                amplitude = (outgoing@source)*np.prod(np.sinc(kd*directions/(2*np.pi)),1)[:,None]
                electric = amplitude[:,:3]
                if count==6:
                    electric -= np.cross(directions,amplitude[:,3:])
                result[wanted, :, j][part] = np.einsum('nai,ni->na',receive,electric)
    result *= k*k*d**3/(4*np.pi)
    return result[:,[0,1,0,1],[0,1,1,0]], max(iterations), worst


def solve_volume(t, labels, names, blocks, materials, root, opts, freq, az, el, transmitter,
                 plan, progress, cancel, budget, compare):
    if not isinstance(blocks,dict) or set(blocks)-set(names)-{'*'}:
        raise ValueError("Map every volume block to two explicitly named media")
    specs = [blocks.get(name,blocks.get('*')) for name in names]
    if any(not isinstance(spec,dict) or set(spec)!={'minus','plus'} for spec in specs):
        raise ValueError("Volume cells need only named plus and minus media")
    if set(materials)&{'air','pec'} or not materials:
        raise ValueError("Define at least one volume material. air and pec are reserved")
    pairs = sides(specs)
    for pair in pairs:
        if 'pec' in pair or any(v!='air' and v not in materials for v in pair):
            raise ValueError("FFT volume currents require defined bulk materials without metal, sheets or impedances")
    representative = {'air':'air'}
    distinct = {}
    for name,spec in materials.items():
        if not isinstance(spec,dict):
            raise ValueError("Specify volume properties in a dictionary")
        match = next((key for key,item in distinct.items() if item==spec),None)
        if match is None:
            distinct[name] = spec
        representative[name] = name if match is None else match
    pairs = [(representative[a],representative[b]) for a,b in pairs]
    keep = np.array([a!=b for a,b in pairs])[labels]
    if not keep.any():
        raise ValueError("Volume discretization needs at least one boundary against air")
    used, ids = np.unique(labels[keep],return_inverse=True)
    pairs = [pairs[i] for i in used]
    mesh, junction = prepare_regions(t[keep], ids.ravel(), [dict(minus=a,plus=b) for a,b in pairs],
                                     weld=opts.weld_m, cancel=cancel)
    r, pol = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
    diagnostics = []
    result = None if plan else np.empty((len(az),len(el),len(freq),4),complex)
    changes = None
    extent = np.ptp(mesh.points,axis=0)
    center = (mesh.points.min(0)+mesh.points.max(0))/2
    for i,ghz in enumerate(freq):
        check(cancel)
        records, fields = [], []
        k = 2*np.pi*ghz*1e9/C0
        base = opts.volume_cells if opts.volume_cells is not None else {'survey':10,'standard':16,'fine':24}[opts.quality]
        if type(base) is not int or not 4<=base<=1024:
            raise ValueError("volume_cells must be an integer from 4 through 1024")
        base = max(base,int(np.ceil(mesh.size*k*12/(2*np.pi))))
        project_grid = opts.volume_extrapolate
        if project_grid is None:
            project_grid = opts.volume_cells is None and opts.quality!='survey'
        repeats = [base,math.ceil(base*1.6)] if project_grid or opts.verify or opts.strict else [base]
        for cells in repeats:
            start = perf_counter()
            d = mesh.size/cells
            shape = tuple(int(np.ceil(x/d-1e-10)) for x in extent)
            if min(shape)<3:
                raise ValueError("Too few cells across the thin direction. Increase volume_cells")
            padded = math.prod(next_fast_len(2*n-1) for n in shape)
            mem = int(120e6+16*(padded*32+math.prod(shape)*300))
            illuminations = len(r) if transmitter is None else 1
            sampling = None
            if (opts.angular_interpolation and transmitter is None and
                    not (opts.strict or opts.verify)):
                from .cuts import make
                half = .5*np.asarray(shape)*d
                sampling = make(az,el,np.array([center-half,center+half]),k)
                if sampling is not None:
                    mem += 16*4*len(r)*12+16*256*sampling.count
                    illuminations = sampling.cost
            magnetic = any('mu' in item or 'table' in item for item in distinct.values())
            step = .00065+padded*math.log2(padded)*1.45e-8
            seconds = 1.+2*illuminations*20*step*(1.85 if magnetic else 1.)
            info = dict(ghz=float(ghz),method='volume',cell_m=d,shape=shape,estimated_bytes=mem,
                        estimated_seconds=seconds, budget_bytes=budget, alerts=[], notes=[])
            records.append(info)
            if sampling is not None:
                info['angular_plan'] = dict(requested=len(r),estimated_looks=illuminations,
                    fallback_looks=len(r)+sampling.count*len(sampling.fixed))
                info['notes'].append("Time estimate assumes the angular holdout and Fourier tail pass")
            if progress:
                progress(f"{ghz:g} GHz, volume grid {shape}. Estimated {mem/1e9:.2f} GB and {seconds:.1f} s.")
            if plan:
                continue
            if mem>budget:
                raise ValueError(f"FFT workspace needs approximately {mem/1e9:.2f} GB, over the memory budget")
            lower = center-.5*d*np.array(shape)
            active,points,chi = _grid(mesh,pairs,distinct,ghz,root,shape,d,lower,4, cancel)
            principal = np.max(np.linalg.norm(chi+np.eye(3),ord=2,axis=(2,3)),axis=0)
            index = np.sqrt(np.prod(principal))
            ppw = 2*np.pi/(k*d*index)
            if ppw<7.:
                raise ValueError(f"Only {ppw:.2f} cells per internal wavelength. Increase volume_cells")
            if junction:
                info['alerts'].append("Mixed cells near material junctions have approximate interface normals")
            if ppw<12:
                info['alerts'].append("Fewer than twelve cells per internal wavelength")
            if index>2:
                info['alerts'].append("High-contrast volume model requires a convergence check")
            conv = Convolution(shape,k*d,active,chi.shape[1]==2,cancel)
            if sampling is None:
                f,it,res = _fields(points,chi,k*d,d,conv,r,pol,transmitter,2.e-7,cancel,progress)
            else:
                from .cuts import sample
                logs = []
                def evaluate(directions,polarization):
                    values,steps,err = _fields(points,chi,k*d,d,conv,directions,polarization,None,
                                               2.e-8,cancel,progress)
                    logs.append((steps,err))
                    return values
                f,info['angular'] = sample(sampling,evaluate,cancel)
                it,res = map(max,zip(*logs))
                del evaluate
            fields.append(f)
            info.update(dof=3*len(active)*chi.shape[1],max_iterations=it,relative_residual=res,
                        seconds=perf_counter()-start)
            del conv, chi, active, points
        if plan:
            diagnostics.extend(records)
            continue
        info = records[-1]
        if len(fields)>1:
            if changes is None:
                changes = np.zeros(result.shape,np.float32)
            changes[:,:,i] = compare(fields[-1],fields[0],info).reshape(len(az),len(el),4)
            info['coarser'] = records[0]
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
        else:
            info['alerts'].append("Experimental volume discretization. Check by increasing volume_cells")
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
    check(cancel)
    return diagnostics if plan else Result(az,el,freq,result,diagnostics,transmitter,changes)
