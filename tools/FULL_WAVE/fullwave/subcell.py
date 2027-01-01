"""Integration of tabulated constitutive laws inside occupied volume cells."""
from __future__ import annotations

import numpy as np

from .spatial import _gradient
from .topology import check


def validate(a,key,*,polarization=True):
    """Check tensors before averaging. Only the polarization iteration limits contrast."""
    if not np.isfinite(a).all():
        raise ValueError(f"Nonfinite volume material in {key}")
    if a.ndim==1:
        gain,minimum,contrast = np.max(a.imag),np.min(a.real),np.max(abs(a-1.))
    else:
        if not np.allclose(a,a.transpose(0,2,1),atol=1.e-12,rtol=1.e-12):
            raise ValueError(f"Only reciprocal symmetric tensors are supported for {key}")
        gain = np.max(np.linalg.eigvalsh(a.imag))
        minimum = np.min(np.linalg.eigvalsh(a.real))
        if polarization:
            contrast = np.max(np.linalg.norm(a-np.eye(3),ord=2,axis=(1,2)))
    if gain>1.e-12:
        raise ValueError("Active tensor. Imaginary part must be negative semidefinite")
    if minimum<=0.:
        raise ValueError("The volume method requires positive real principal values")
    if polarization and contrast>8.:
        raise ValueError("Volume contrast is too high for the polarization iteration")
    return np.asarray(a)


def moments(a,b):
    """Integrals of 1,t,t² divided by a+(b−a)t from zero to one.

    Positive real part keeps the segment on one branch of log. Switch
    to the convergent expansion before divided differences lose digits.
    """
    if min(abs(a).min(),abs(b).min())<1.e-12:
        raise ValueError("A varying normal material coefficient is too close to zero to average")
    out = np.empty((3,len(a)),complex)
    step = b-a
    small = abs(step)<.1*abs(a)
    if np.any(small):
        z = -step[small]/a[small]
        acc = np.zeros((3,len(z)),complex)
        for k in range(16,0,-1):
            acc *= z
            acc += np.array([1./k,1./(k+1),1./(k+2)])[:,None]
        out[:,small] = acc/a[small]
    if np.any(~small):
        x,d = a[~small],step[~small]
        out[0,~small] = (np.log(b[~small])-np.log(x))/d
        out[1,~small] = (1.-x*out[0,~small])/d
        out[2,~small] = (.5-x*out[1,~small])/d
    return out


def laminate(x,values,axis,cancel=None,*,interval=None):
    """Continuous tangential fields and normal flux for a linear spline tensor."""
    inv,normal,planar = 0j,np.zeros(3,complex),np.zeros((3,3),complex)
    if interval is None:
        start,stop,left,right = 0,len(x)-1,x[0],x[-1]
    else:
        start,stop,left,right = interval
    for first in range(start,stop,4096):
        check(cancel)
        last = min(stop,first+4096)
        sl = slice(first,last+1)
        line,t = x[sl],values[sl]
        if interval is not None and (first==start or last==stop):
            line,t = line.copy(),t.copy()
            if first==start:
                line[0],t[0] = left,at(x,values,np.array([left]))[0]
            if last==stop:
                line[-1],t[-1] = right,at(x,values,np.array([right]))[0]
        t = matrix(t)
        weights = np.diff(line)/(right-left)
        a,b = t[:-1],t[1:]
        m0,m1,m2 = moments(a[:,axis,axis],b[:,axis,axis])*weights
        u = a[:,:,axis]
        v = b[:,:,axis]-u
        inv += m0.sum()
        normal += m0@u+m1@v
        # Bilinear products, including the correction for off-diagonal
        # normal coupling. Complex conjugation would change the medium.
        planar += np.einsum('i,ijk->jk',weights*.5,a+b)
        planar -= u.T@(u*m0[:,None]+v*m1[:,None])
        planar -= v.T@(u*m1[:,None]+v*m2[:,None])
    planar[axis,:] = planar[:,axis] = 0.
    normal[axis] = 1.
    tensor = planar+np.outer(normal,normal)/inv
    return .5*(tensor+tensor.T)


def matrix(values):
    return values[:,None,None]*np.eye(3) if values.ndim==1 else values


def at(x,values,q):
    i = np.clip(np.searchsorted(x,q,side='right')-1,0,len(x)-2)
    weight = (q-x[i])/(x[i+1]-x[i])
    if values.ndim==3:
        weight = weight[:,None,None]
    return (1.-weight)*values[i]+weight*values[i+1]


def coverage(x,position,key):
    tol = 64*np.finfo(float).eps*max(1.,abs(x[0]),abs(x[-1]))
    if position.min()<x[0]-tol or position.max()>x[-1]+tol:
        raise ValueError(f"Spatial {key} grid must cover all sampled points in meters")
    return np.clip(position,x[0],x[-1])


def record(info,name,key,kind,total,changed,maximum,**extra):
    if info is None:
        return
    item = dict(region=name,property=key,method=kind,cells=int(total),
                corrected=int(changed),max_relative_change=float(maximum),**extra)
    info.setdefault('volume_sampling',[]).append(item)
    if maximum>.01:
        info['alerts'].append(f"Spatial {key} of {name} varies within volume cells. "
                              f"The largest averaging change is {maximum:.2%}. "
                              "Refine the grid or model the material boundaries explicitly")


def layers(x,values,axis,points,d,bounds,info,name,key,cancel):
    """Split an integration interval at every internal change of slope.

    Keep the center rule on smooth affine cells. Detect redundant knots
    by comparing them with the chord. Near a curved cut this is a local
    plane approximation even after clipping to the region's extent.
    """
    if len(x)<2:
        return np.broadcast_to(matrix(values)[0],(len(points),3,3))
    p,inverse,count = np.unique(points[:,axis],return_inverse=True,return_counts=True)
    inverse = inverse.reshape(-1)
    q = coverage(x,p,key)
    data = matrix(at(x,values,q)).copy()
    length,corrected,peak = 0,0,0.
    for j,center in enumerate(p):
        check(cancel)
        a = max(center-d*.5,bounds[0][axis],x[0])
        b = min(center+d*.5,bounds[1][axis],x[-1])
        lo,hi = np.searchsorted(x,a,side='right'),np.searchsorted(x,b,side='left')
        if lo>=hi:
            continue
        edges = np.array([a,b])
        samples = at(x,values,edges)
        # A region clamp or a redundant interpolation point must not
        # manufacture an interface on an exactly linear property.
        curved = False
        for first in range(lo,hi,4096):
            check(cancel)
            sl = slice(first,min(hi,first+4096))
            if not np.allclose(at(edges,samples,x[sl]),values[sl],rtol=1.e-12,atol=1.e-12):
                curved = True
                break
        if not curved:
            continue
        result = laminate(x,values,axis,cancel,interval=(lo-1,hi,a,b))
        relative = float(np.linalg.norm(result-data[j])/max(1.,np.linalg.norm(data[j])))
        peak = max(peak,relative)
        length += int(hi-lo)
        if relative>1.e-12:
            data[j] = result
            corrected += count[j]
    record(info,name,key,'laminate',len(points),corrected,peak,axis='xyz'[axis],interior_knots=length)
    return validate(data,key)[inverse]


def table(spec,points,d,bounds,info,name,key,cancel,root='.'):
    """Return averaged tensors only for a supported spatial table."""
    if not isinstance(spec,dict):
        return None
    if set(spec)=={'axis','at_m','values'}:
        x,v = _gradient(spec)
        for first in range(0,len(x),4096):
            check(cancel)
            validate(v[first:first+4096],key)
        return layers(x,v,'xyz'.index(spec['axis']),points,d,bounds,info,name,key,cancel)
    if set(spec)=={'grid'}:
        from .grid_data import GridInput
        g = spec['grid']
        grid = g if isinstance(g,GridInput) else GridInput(root,g,key,cancel)
        grid.evaluator()
        for x,p in zip(grid.axes,points.T):
            coverage(x,p,key)
        if not hasattr(grid,'volume_axis'):
            grid.volume_axis = classify(grid.values,key,cancel)
        if grid.volume_axis is None:
            return averaged(grid,points,d,bounds,info,name,key,cancel)
        axis = grid.volume_axis
        line = np.moveaxis(grid.values,axis,0)[:,0,0]
        return layers(grid.axes[axis],line,axis,points,d,bounds,info,name,key,cancel)
    return None


def classify(values,key,cancel):
    """Check all knots and detect a one-dimensional table, in either file order."""
    size = values.shape[:3]
    for first in range(0,np.prod(size),4096):
        check(cancel)
        index = np.arange(first,min(first+4096,np.prod(size)))
        validate(values[np.unravel_index(index,size)],key)
    for axis in np.argsort(size)[::-1]:
        data = np.moveaxis(values,axis,0)
        line = data[:,:1,:1]
        for a,b in np.nditer((data,line),flags=['external_loop','buffered'],buffersize=16384):
            check(cancel)
            if np.any(a!=b):
                break
        else:
            return int(axis)
    return None


def rule(x,p,d,lower,upper,key):
    """Identify source hats intersecting each cell on one axis.

    Only split when an interpolation knot falls strictly inside.
    In an unbroken interval a symmetric cell average is its midpoint.
    """
    centers,rows = np.unique(p,return_inverse=True)
    q = coverage(x,centers,key)
    a = np.maximum(centers-.5*d,max(x[0],lower))
    b = np.minimum(centers+.5*d,min(x[-1],upper))
    if len(x)==1:
        i = j = np.zeros(len(q),dtype=np.intp)
    else:
        i = np.clip(np.searchsorted(x,a,side='right')-1,0,len(x)-2)
        j = np.clip(np.searchsorted(x,b,side='left'),i+1,len(x)-1)
    return (x,q,a,b,i,j-i+1),rows.reshape(-1)


def weight(rule_data,c,offset):
    """Integrate individual piecewise-linear basis functions on clipped cells."""
    x,q,a,b,start,count = rule_data
    i = start[c]+offset
    if len(x)==1:
        return i,np.ones(len(c))
    # Interpolation in a single interval.
    left = start[c]
    h = (q[c]-x[left])/(x[left+1]-x[left])
    w = np.where(offset==0,1.-h,h)
    split = count[c]>2
    if np.any(split):
        j = i[split]
        lo,hi = a[c[split]],b[c[split]]
        area = np.zeros_like(lo)
        for neighbor in (j-1,j+1):
            # Values of this hat at the clipped ends of each ramp.
            k = np.clip(neighbor,0,len(x)-1)
            e,f = x[j],x[k]
            l = np.maximum(lo,np.minimum(e,f))
            r = np.minimum(hi,np.maximum(e,f))
            h = np.where(j!=k,e-f,1.)
            area += .5*np.maximum(0.,r-l)*((l-f)+(r-f))/h
        w[split] = area/(hi-lo)
    return i,w


def averaged(grid,points,d,bounds,info,name,key,cancel):
    """Exact box integration of a trilinear grid on cells crossing knots.

    A three-dimensional material map need not have a single layer normal.
    Use a volume average there, retaining a refinement warning. Traverse
    the tensor product in chunks so a dense map cannot force a dense
    restriction matrix or a second copy of the source table.
    """
    rules,index = zip(*(rule(x,p,d,lo,hi,key) for x,p,lo,hi in
                        zip(grid.axes,points.T,*bounds)))
    counts = np.array([r[-1][ix] for r,ix in zip(rules,index)])
    selected = np.flatnonzero((counts>2).any(axis=0))
    result = np.empty((len(points),3,3),complex)
    for first in range(0,len(points),4096):
        check(cancel)
        sl = slice(first,first+4096)
        result[sl] = matrix(grid.evaluator()(points[sl]))
    if not len(selected):
        record(info,name,key,'trilinear',len(points),0,0.,integrated=0)
        return result
    sizes = np.prod(counts[:,selected],axis=0)
    end = np.cumsum(sizes)
    total = end[-1]
    integrated = np.zeros((len(selected),)+grid.values.shape[3:],complex)
    for first in range(0,total,8192):
        check(cancel)
        pos = np.arange(first,min(first+8192,total))
        row = np.searchsorted(end,pos,side='right')
        ids = selected[row]
        local = pos-end[row]+sizes[row]
        w = np.ones(len(pos))
        src = []
        for axis,(r,ix) in enumerate(zip(rules,index)):
            local,off = np.divmod(local,counts[axis,ids])
            j,factor = weight(r,ix[ids],off)
            src.append(j)
            w *= factor
        if integrated.ndim==3:
            w = w[:,None,None]
        jumps = np.r_[0,np.flatnonzero(np.diff(row))+1]
        integrated[row[jumps]] += np.add.reduceat(grid.values[tuple(src)]*w,jumps,axis=0)
    peak,corrected = 0.,0
    for first in range(0,len(selected),4096):
        check(cancel)
        sl = slice(first,first+4096)
        ids = selected[sl]
        z = matrix(integrated[sl])
        old = result[ids]
        change = np.linalg.norm(z-old,axis=(1,2))/np.maximum(1.,np.linalg.norm(old,axis=(1,2)))
        peak = max(peak,float(change.max()))
        active = change>1.e-12
        corrected += int(active.sum())
        result[ids[active]] = z[active]
    record(info,name,key,'trilinear',len(points),corrected,peak,integrated=int(len(selected)))
    return result


def refined_line(x,v,point,axis,evaluate,cancel):
    """Bisect curved intervals on a one-dimensional callable trace."""
    span = x[-1]-x[0]
    work = np.arange(len(x)-1)
    while len(work):
        check(cancel)
        m = .5*(x[work]+x[work+1])
        p = np.tile(point,(len(m),1))
        p[:,axis] = m
        data = evaluate(p)
        change = np.max(abs(data-.5*(v[work]+v[work+1])),axis=(1,2))
        mask = ((change>1.e-6)&(x[work+1]-x[work]>span*1.e-8)&
                (m>x[work])&(m<x[work+1]))
        if not np.any(mask):
            break
        insert = work[mask]+1
        if len(x)+len(insert)>8193:
            raise ValueError("Rapid variation within a cell. Tabulate the profile or refine volume_cells")
        x = np.insert(x,insert,m[mask])
        v = np.insert(v,insert,data[mask],axis=0)
        starts = insert+np.arange(len(insert))
        work = np.column_stack((starts-1,starts)).ravel()
    return x,v


def probe(law,points,d,bounds,ghz,root,info,name,key,cancel):
    """Identify simple stratification in a sampled function.

    A plane profile has to match all centers and independent transverse
    samples. No finite collection of probes certifies a black-box law.
    """
    from .spatial import sampler
    evaluate = sampler(law,ghz,root,key)
    def checked(p):
        check(cancel)
        return validate(evaluate(p),key)
    values = np.empty((len(points),3,3),complex)
    for first in range(0,len(points),4096):
        sl = slice(first,first+4096)
        values[sl] = checked(points[sl])
    candidates = []
    for axis in range(3):
        p,rep,row = np.unique(points[:,axis],return_index=True,return_inverse=True)
        row = row.reshape(-1)
        z = values[rep]
        consistent = True
        for first in range(0,len(points),4096):
            check(cancel)
            sl = slice(first,first+4096)
            if not np.allclose(values[sl],z[row[sl]],atol=1.e-12,rtol=1.e-12):
                consistent = False
                break
        if not consistent:
            continue
        a = np.maximum(p-.5*d,bounds[0][axis])
        b = np.minimum(p+.5*d,bounds[1][axis])
        q = np.linspace(a,b,9,axis=1)
        lines = np.empty((*q.shape,3,3),complex)
        for j in range(q.shape[1]):
            test = points[rep].copy()
            test[:,axis] = q[:,j]
            lines[:,j] = checked(test)
        if not np.allclose(lines,z[:,None],atol=1.e-12,rtol=1.e-12):
            candidates.append((axis,q,lines,rep,row))
    if len(candidates)==1:
        axis,q,lines,rep,row = candidates[0]
        # Change both transverse coordinates and verify a different
        # interior value in each cell. Bound query and check sizes.
        consistent = True
        for first in range(0,len(points),4096):
            sl = slice(first,first+4096)
            ix = row[sl]
            j = (np.arange(len(ix))+first)%9
            test = np.clip(points[sl]+d*np.array([-.27,.23,.31]),*bounds)
            test[:,axis] = q[ix,j]
            if not np.allclose(checked(test),lines[ix,j],atol=1.e-12,rtol=1.e-12):
                consistent = False
                break
        if consistent:
            data = values[rep].copy()
            peak,changed,total = 0.,0,0
            counts = np.bincount(row)
            for i,(x,t) in enumerate(zip(q,lines)):
                check(cancel)
                if x[-1]<=x[0] or np.any(np.diff(x)<=0.):
                    raise ValueError("Cannot resolve the volume cell in the supplied coordinates")
                if np.allclose(t,at(x[[0,-1]],t[[0,-1]],x),rtol=1.e-12,atol=1.e-12):
                    continue
                x,v = refined_line(x,t,points[rep[i]],axis,checked,cancel)
                total += len(x)
                result = laminate(x,v,axis,cancel)
                change = float(np.linalg.norm(result-data[i])/max(1.,np.linalg.norm(data[i])))
                peak = max(peak,change)
                if change>1.e-12:
                    data[i] = result
                    changed += counts[i]
            record(info,name,key,'sampled laminate',len(points),changed,peak,
                   axis='xyz'[axis],integrated_knots=total)
            return validate(data,key)[row]
        if info is not None:
            info['alerts'].append(f"Callable {key} of {name} varies transversely within cells. "
                                  "Supply a table or refine the volume grid")
    if len(candidates)>1 and info is not None:
        info['alerts'].append(f"Callable {key} of {name} varies in multiple directions within cells. "
                              "Supply a table or refine the volume grid")
    record(info,name,key,'sampled centers',len(points),0,0.)
    return values
