"""Cyclic current sectors for polygon rings and repeated noncircular wedges.

The polygonal wedges belong to the input. Refinement subdivides each flat
strip in its original planes. No assumption of a smooth circular skin.
"""
from __future__ import annotations

from dataclasses import dataclass,replace
from time import perf_counter
import math

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .topology import check, norm, index, orient
from .dihedral import Wedge,Reflection
from .blocked import product as modal_product


@dataclass
class Profile:
    center: np.ndarray
    axis: int
    count: int
    phase: float
    points: np.ndarray
    strips: list
    error: float

    def rotation(self):
        u,v = (self.axis+1)%3,(self.axis+2)%3
        angle = 2*np.pi/self.count
        r = np.eye(3)
        r[u,u] = r[v,v] = np.cos(angle)
        r[v,u] = np.sin(angle)
        r[u,v] = -r[v,u]
        return r


def _rings(m,axis,cancel,junctions=False):
    """Accept only complete, equally spaced, cophasal rings and complete strips."""
    center = m.points.mean(axis=0)
    u,v = (axis+1)%3,(axis+2)%3
    center[axis] = (m.points[:,axis].min()+m.points[:,axis].max())*.5
    p = m.points-center
    radius = np.hypot(p[:,u],p[:,v])
    rz = np.column_stack([radius,p[:,axis]])
    tol = m.size*1.25e-7
    # A ring must be a local cluster in radius and height. Bound the
    # neighborhood count before building its adjacency.
    tree = cKDTree(rz)
    sizes = tree.query_ball_point(rz,tol,return_length=True)
    sides = int(sizes.max())
    if sides<12 or sides>256 or len(p)>100000:
        return None
    if np.any((radius>tol)&(sizes!=sides)) or np.any((radius<=tol)&(sizes!=1)):
        return None
    check(cancel)
    pairs = tree.query_pairs(tol,output_type='ndarray')
    count,labels = connected_components(coo_matrix((np.ones(len(pairs)),pairs.T),
                                                   shape=(len(p),len(p))),directed=False)
    sizes = np.bincount(labels)
    nodes = np.column_stack([np.bincount(labels,weights=a)/sizes for a in rz.T])
    nodes[sizes==1,0] = 0.
    angles = np.arctan2(p[:,v],p[:,u])
    start = angles[np.argmax(radius)]
    period = 2*np.pi/sides
    rays = np.rint((angles-start)/period).astype(int)%sides
    rays[radius<=tol] = -1
    phi = start+rays*period
    reconstructed = np.zeros_like(p)
    reconstructed[:,u] = nodes[labels,0]*np.cos(phi)
    reconstructed[:,v] = nodes[labels,0]*np.sin(phi)
    reconstructed[:,axis] = nodes[labels,1]
    mismatch = float(norm(p-reconstructed).max())
    if mismatch>tol or len(np.unique(labels*(sides+1)+rays))!=len(p):
        return None
    # Each triangular half belongs to one meridian strip and one angular
    # sector. A complete strip covers each sector once at either ring.
    a,b,c = np.sort(labels[m.faces],axis=1).T
    if (a==c).any() or ((a!=b)&(b!=c)).any():
        return None
    e = rays[m.faces]
    sector = np.where((e==0).any(1)&(e==sides-1).any(1),sides-1,
                      np.where(e<0,sides,e).min(1))
    if not np.all((e<0)|(e==sector[:,None])|(e==((sector[:,None]+1)%sides))):
        return None
    if not ((e==sector[:,None]).any(1)&(e==(sector[:,None]+1)%sides).any(1)).all():
        return None
    strips, ids = np.unique(np.column_stack([a,c]),return_inverse=True,axis=0)
    ids = ids.ravel()
    graph = np.bincount(strips.ravel(),minlength=count)
    if not junctions and np.any(graph!=np.where(sizes==1,1,2)):
        return None
    found = []
    for i,(x,y) in enumerate(strips):
        which = ids==i
        blocks = np.unique(m.block[which])
        if len(blocks)!=1:
            return None
        for ring in (x,y):
            # One triangle has its base on each nondegenerate ring.
            num = np.bincount(sector[which&(b==ring)],minlength=sides)
            if np.any(num!=int(sizes[ring]>1)):
                return None
        found.append((x,y,int(blocks[0])))
    return Profile(center,axis,sides,float(start),nodes,found,mismatch)


def detect_profile(mesh,cancel=None,*,junctions=False):
    if len(mesh.points)>100000:
        return None
    for axis in np.argsort(-np.ptp(mesh.points,axis=0)):
        check(cancel)
        result = _rings(mesh,int(axis),cancel,junctions)
        if result is not None:
            return result
    return None


def reduce_lines(g,h,cancel=None):
    """Only remove truly straight, unbranched runs of the same material."""
    p = g.points
    neighbor = [[] for _ in p]
    for i,(a,b,key) in enumerate(g.strips):
        neighbor[a].append((b,i,key))
        neighbor[b].append((a,i,key))
    # Require noise on the scale of double arithmetic. The larger tolerance
    # for detecting a rotational symmetry is not a simplification tolerance.
    tol = 256.*np.finfo(float).eps*np.max(np.ptp(p,axis=0))
    locked = np.ones(len(p),bool)
    for k,adjacent in enumerate(neighbor):
        if len(adjacent)!=2 or p[k,0]==0.:
            continue
        (a,_,one),(b,_,two) = adjacent
        if one!=two:
            continue
        u,v = p[k]-p[a],p[b]-p[k]
        if u@v<=0.:
            continue
        cross = u[0]*v[1]-u[1]*v[0]
        locked[k] = abs(cross)>tol*np.linalg.norm(u+v)
    used = set()
    replacement = {}
    omitted = set()
    maximum = 0.
    for start in np.flatnonzero(locked):
        check(cancel)
        for end,i,key in neighbor[start]:
            if i in used:
                continue
            path = [start,end]
            edges = [i]
            used.add(i)
            while not locked[end]:
                a,b = neighbor[end]
                end,i,_ = b if a[1]==edges[-1] else a
                if i in used:
                    raise ValueError('Repeated strip in a straight meridian')
                path.append(end)
                edges.append(i)
                used.add(i)
            if len(edges)<3:
                continue
            x = p[path]-p[start]
            line = x[-1]
            length = np.linalg.norm(line)
            if (length==0. or len(edges)<1.5*math.ceil(length/h) or
                    np.any(np.diff(x@line)<=0.)):
                continue
            # A long chain of tiny turns can accumulate a macroscopic bend.
            distance = abs(x[:,0]*line[1]-x[:,1]*line[0]).max()/length
            if distance>tol or p[start,0]==p[end,0]==0.:
                continue
            keep = min(edges)
            omitted.update(edges)
            omitted.remove(keep)
            replacement[keep] = (min(start,end),max(start,end),key)
            maximum = max(maximum,float(distance))
    strips = [replacement.get(i,strip) for i,strip in enumerate(g.strips) if i not in omitted]
    info = dict(input_strips=len(g.strips),mesh_strips=len(strips),
                chains=len(replacement),maximum_deviation_m=maximum)
    return replace(g,strips=strips),info


def circular_resolution(profile,h,k,smooth,quality):
    """Report polygon sag and optionally resample ideal circles.

    Preserve all input vertices and the piecewise linear meridian.
    Each added azimuthal vertex lies on the circle, only when requested.
    The phase scale is twice the wavenumber times the radial sag.
    """
    radius = float(profile.points[:,0].max())
    original = profile.count
    def sag(n):
        return 2.*radius*math.sin(math.pi/(2*n))**2
    n = original
    if smooth:
        target = {'survey':.005,'standard':.002,'fine':.001}[quality]
        # 1-cos(pi/n) <= pi^2/(2 n^2). Also keep chord lengths at
        # or below the spacing over the largest ring.
        needed = max(math.pi*math.sqrt(k*radius/target),2*math.pi*radius/h)
        n *= max(1,math.ceil(needed/original))
        if n>4096:
            raise ValueError("Requested smooth revolution needs too many angular sectors")
    info = dict(input_sides=original,mesh_sides=n,assume_circular=bool(smooth),
                maximum_radius_m=radius,input_sag_m=sag(original),mesh_sag_m=sag(n),
                input_phase_rad=2*k*sag(original),mesh_phase_rad=2*k*sag(n))
    return replace(profile,count=n),info


def ring_mesh(profile,h,grading,cancel=None,local=False,kind='pec',*,mirror=False):
    """Subdivide the original meridians and polygon edges consistently."""
    g = profile
    a = g.axis
    u,v = (a+1)%3,(a+2)%3
    radius = g.points[:,0].max()
    chord = 2*radius*np.sin(np.pi/g.count)
    sub = max(1,math.ceil(chord/h))
    if sub*g.count>150000:
        raise ValueError("The rotational mesh is too large. Reduce the frequency or model size")
    phi = g.phase+np.arange(g.count+1)*(2*np.pi/g.count)
    rim = np.zeros((len(phi),3))
    rim[:,u],rim[:,v] = np.cos(phi),np.sin(phi)
    frac = (np.arange(sub)/sub)[None,:,None]
    span = (rim[:-1,None]*(1-frac)+rim[1:,None]*frac).reshape(-1,3)
    def ring(node):
        r,z = node
        p = g.center+r*span
        p[:,a] += z
        return p
    ts,blocks = [],[]
    for x,y,tag in g.strips:
        check(cancel)
        begin,end = g.points[x],g.points[y]
        length = np.linalg.norm(end-begin)
        count = max(1, math.ceil(length/h))
        if count*g.count*sub>150000:
            raise ValueError("The rotational mesh is too large. Reduce the frequency or model size")
        if local and count>1:
            # Bound every meridian edge, including the long middle of a
            # cylinder. Grade only the first two rows at a change of slope.
            while True:
                d = np.arange(count)
                weight = np.minimum(1.,grading*1.54**np.minimum(30,np.minimum(d,d[::-1])))
                if weight.sum()*h>=length:
                    break
                count += 1
            t = np.r_[0.,np.cumsum(weight)/weight.sum()]
        else:
            t = np.linspace(0.,1.,count+1)
            t -= (1.-grading)*np.sin(t*2*np.pi)/(2*np.pi)
        if count*g.count*sub>150000:
            raise ValueError("The rotational mesh is too large. Reduce the frequency or model size")
        # Count before allocating. A fan incident to an axis vertex
        # always contributes one face instead of a full trapezoid.
        per = 4 if mirror else 2
        new = count*per-(per-1)*(int(begin[0]==0.)+int(end[0]==0.))
        if (len(ts)+new)*len(span)>350000:
            raise ValueError("Rotational mesh exceeds the face limit")
        line = (1.-t[:,None])*begin+t[:,None]*end
        line[[0,-1]] = [begin,end]
        prev = ring(line[0])
        for i,node in enumerate(line[1:]):
            nxt = ring(node)
            a1,b1 = np.roll(prev,-1,axis=0),np.roll(nxt,-1,axis=0)
            if mirror and line[i,0]>0 and node[0]>0:
                # Each polygon strip is planar. Its four-corner mean
                # lies inside it and commutes with every mirror. Keep
                # pole fans unchanged to avoid degenerate elements.
                c = ((prev+a1)+(nxt+b1))*.25
                ts.extend(np.stack([p,q,c],1) for p,q in
                          ((prev,nxt),(nxt,b1),(b1,a1),(a1,prev)))
                blocks.extend([tag]*4)
            elif i%2:
                if line[i,0]>0:
                    ts.append(np.stack([prev,nxt,a1],1))
                    blocks.append(tag)
                if node[0]>0:
                    ts.append(np.stack([nxt,b1,a1],1))
                    blocks.append(tag)
            else:
                if node[0]>0:
                    ts.append(np.stack([prev,nxt,b1],1))
                    blocks.append(tag)
                if line[i,0]>0:
                    ts.append(np.stack([prev,b1,a1],1))
                    blocks.append(tag)
            prev = nxt
    if len(ts)*len(span)>350000:
        raise ValueError("Rotational mesh exceeds the face limit")
    m = index(np.concatenate(ts),np.repeat(blocks,len(span)))
    if kind!='region':
        # A region fan requires the named sides for its orientation. The
        # transmission assembly orients those faces before computing maps.
        orient(m,allow_open=kind=='sheet',junctions=kind=='sheet')
    m.notes.append(f"Retained {g.count} polygon wedges. Maximum vertex mismatch {g.error:.3g} m")
    if mirror:
        m.notes.append("Used four triangles per trapezoid to preserve both angular mirrors")
    return m


@dataclass
class Modes:
    index: np.ndarray
    sign: np.ndarray
    profile: Profile | Wedge
    pair: Reflection | None = None

    @property
    def rows(self):
        return self.index[0]

    def fold(self,k,r,pol):
        g = self.profile
        u,v = (g.axis+1)%3,(g.axis+2)%3
        period = 2*np.pi/g.count
        phi = np.arctan2(r[:,v],r[:,u])
        a = np.rint(phi/period)*period
        rotation = np.tile(np.eye(3),(len(a),1,1))
        rotation[:,u,u] = rotation[:,v,v] = np.cos(a)
        rotation[:,v,u] = -np.sin(a)
        rotation[:,u,v] = np.sin(a)
        x = (rotation@r[:,:,None])[:,:,0]
        e = pol@rotation.transpose(0,2,1)
        radial = np.hypot(x[:,u],x[:,v])
        x[radial<1.e-14,u] = x[radial<1.e-14,v] = 0.
        _,take,inv = np.unique(np.round(x,13),axis=0,return_index=True,return_inverse=True)
        inv = inv.ravel()
        turn = e@e[take[inv]].transpose(0,2,1)
        phase = np.exp(2j*k*((r-x[take[inv]])@g.center))
        def unfold(response):
            return turn@response[inv]@turn.transpose(0,2,1)*phase[:,None,None]
        return x[take],e[take],unfold


def orbit_map(m,profile,magnetic_edges=None):
    from .assembly import fluxes
    from .symmetry import _edge_action
    a,edges = fluxes(m)
    direction = a.T@np.repeat(m.triangles.mean(1),3,axis=0)
    perm,sign = _edge_action(m,profile,profile.rotation(),edges,direction,cKDTree(m.points))
    if magnetic_edges is not None:
        lookup = np.full(len(perm),-1)
        lookup[magnetic_edges] = np.arange(len(magnetic_edges))
        index = lookup[perm[magnetic_edges]]
        if index.min(initial=0)<0:
            raise ValueError("Cyclic symmetry changes the material assignment")
        perm = np.r_[perm,len(perm)+index]
        sign = np.r_[sign,sign[magnetic_edges]]
    return _orbits(profile,perm,sign)


def flux_orbits(m,profile,operator,*,pair=False,cancel=None):
    """Rotate every half, including fluxes hidden from the exterior."""
    from .symmetry import flux_action
    maps = []
    for op in getattr(operator,'ops',[operator]):
        maps.append((op.map[:m.faces.size],False))
        if op.both:
            maps.append((op.map[m.faces.size:],True))
    action = flux_action(m,profile,maps,getattr(operator,'load',None))
    check(cancel)
    modes = _orbits(profile,*action(profile.rotation()))
    if pair:
        from .dihedral import pairing
        check(cancel)
        modes.pair = pairing(modes,*action(profile.reflection()),cancel=cancel)
    return modes


def _orbits(profile,perm,sign):
    n = len(perm)
    base = np.arange(n)
    lowest = base.copy()
    cursor = base
    for _ in range(1,profile.count):
        cursor = perm[cursor]
        lowest = np.minimum(lowest,cursor)
    reps = base[base==lowest]
    if len(reps)*profile.count!=n:
        raise ValueError("A current on the rotation axis has a shorter orbit")
    indices = [reps]
    signs = [np.ones(len(reps))]
    for _ in range(1,profile.count):
        signs.append(signs[-1]*sign[indices[-1]])
        indices.append(perm[indices[-1]])
    if (np.any(perm[indices[-1]]!=reps) or np.any(signs[-1]*sign[indices[-1]]!=1) or
            len(np.unique(indices))!=n):
        raise ValueError("Incomplete cyclic current orbits")
    return Modes(np.asarray(indices),np.asarray(signs),profile)


def mirror_check(profile,r,pol,transmitter,z,cancel=None):
    """Test the odd-even reactions in actual meridian mirror planes.

    V and H are defined by the radar frame, which can be rotated relative
    to this ring. Use components along and perpendicular to the plane.
    The caller must exclude anisotropic or angularly varying laws.
    """
    u,v = (profile.axis+1)%3,(profile.axis+2)%3
    period = np.pi/profile.count
    peak = float(np.max(np.abs(z)))
    maximum = 0.
    tested = over = 0
    index = None
    scale = max(1.e-100,peak)
    for start in range(0,len(z),4096):
        check(cancel)
        sl = slice(start,start+4096)
        receiver = r[sl]
        send,source = (receiver,pol[sl]) if transmitter is None else transmitter
        # An axial look lies in every meridian. Choose the less axial
        # direction to select a plane, then independently check both.
        def angle(d):
            return np.arctan2(d[:,v],d[:,u])
        a = np.hypot(receiver[:,u],receiver[:,v])
        b = np.hypot(send[:,u],send[:,v])
        phi = np.where(a>=b,angle(receiver),angle(send))
        theta = profile.phase+period*np.rint((phi-profile.phase)/period)
        normal = np.zeros_like(receiver)
        normal[:,u],normal[:,v] = -np.sin(theta),np.cos(theta)
        def on_plane(d):
            return np.abs(np.sum(normal*d,axis=1))<=2.e-12
        valid = on_plane(receiver)&on_plane(send)
        if not valid.any():
            continue
        def pair(p):
            odd = np.sum(p*normal[:,None,:],axis=2)
            even = np.column_stack([-odd[:,1],odd[:,0]])
            return odd,even
        ro,re = pair(pol[sl])
        so,se = pair(source)
        field = z[sl]
        leak = np.maximum(abs(np.einsum('ni,nij,nj->n',ro,field,se)),
                          abs(np.einsum('ni,nij,nj->n',re,field,so)))
        leak[~valid] = 0.
        tested += int(valid.sum())
        over += int((leak>1.e-4*scale).sum())
        i = int(np.argmax(leak))
        if index is None or leak[i]>maximum:
            maximum = float(leak[i])
            index = start+(i if maximum else int(np.flatnonzero(valid)[0]))
    return dict(directions=tested,above_minus80_db=over,worst_index=index,
                maximum_m=maximum,grid_peak_m=peak,relative_peak=maximum/scale)


def matrix_modes(operator,modes,threads,cancel,stats):
    from scipy.fft import fft
    step = max(8,4_194_304//operator.size)
    count,width = modes.index.shape
    z = np.empty((count,width,width),complex)
    if modes.pair is not None:
        from .dihedral import check_rotation,check_pairs
        stats.modal = dict(rotated_rows=0,rotation_relative=0.)
    for lo in range(0,width,step):
        check(cancel)
        part = slice(lo,lo+step)
        start = perf_counter()
        raw = operator.submatrix(modes.rows[part],threads=threads,cancel=cancel)
        stats.record('assembly',start)
        start = perf_counter()
        t = raw[:,modes.index]*modes.sign
        if modes.pair is not None:
            check_rotation(operator,modes,lo,t,threads,cancel,stats.modal)
        z[:,part] = fft(t,axis=1,workers=threads,overwrite_x=True).swapaxes(0,1)
        stats.record('reduction',start)
        del raw,t
        stats.notify('Assembled modal rows',min(lo+step,width),width)
    if modes.pair is not None:
        start = perf_counter()
        check_pairs(modes,z,cancel,stats.modal)
        stats.record('reduction',start)
    return z


def cyclic_fields(mesh,electric,magnetic,operator,modes,r,pol,transmitter,threads,stats,
                  cancel=None,interpolate=True,probes=None):
    from scipy.fft import fft,ifft
    from .assembly import waves
    from .lowrank import Dense
    from .direct import contract
    k = operator.k0
    mono = transmitter is None
    if mono:
        r,pol,unfold = modes.fold(k,r,pol)
    z = matrix_modes(operator,modes,threads,cancel,stats)
    factors = {}
    used = set()
    peak = 0.
    chunk = max(1,1_250_000//operator.size)
    def projection(r,pol,incident):
        tic = perf_counter()
        data = waves(mesh,electric,k,r,pol,magnetic=magnetic,share=operator.share if incident else 0.,
                     threads=threads,cancel=cancel)
        stats.record('excitation',tic)
        return data
    def modes_of(data,reverse):
        tic = perf_counter()
        reduced = data[modes.index]*modes.sign[:,:,None]
        transform = ifft if reverse else fft
        result = transform(reduced,axis=0,workers=threads,overwrite_x=True)
        stats.record('projection',tic)
        return result
    def currents(i,send):
        nonlocal peak
        peak = max(peak,float(np.max(abs(send))))
        block = z[i]
        active = np.max(abs(send),axis=0)>peak*2.e-13
        if not active.any():
            return None
        used.add(i)
        key = min(i,len(z)-i) if modes.pair is not None else i
        if key not in factors:
            start = perf_counter()
            factors[key] = Dense(z[key],cancel)
            stats.minimum_pivot = min(stats.minimum_pivot,factors[key].pivot)
            stats.record('factor',start)
        start = perf_counter()
        rhs = send if active.all() else send[:,active]
        if key==i:
            x = factors[key].solve(rhs,cancel)
        else:
            x = modes.pair.solve(key,factors[key],rhs,cancel)
        stats.solved_columns += x.shape[1]
        stats.incident_columns += x.shape[1]
        stats.record('solve',start)
        start = perf_counter()
        scale = np.maximum(np.linalg.norm(rhs,axis=0),peak*1.e-12)
        # Keep LU, substitution and the full residual on one BLAS pool.
        error = float(np.max(np.linalg.norm(modal_product(block,x,cancel)-rhs,axis=0)/scale))
        if not np.isfinite(error) or error>1.e-7:
            raise ValueError("A cyclic current mode has a large residual")
        stats.residual = max(stats.residual,error)
        stats.record('residual',start)
        if active.all():
            return x
        result = np.zeros_like(send)
        result[:,active] = x
        return result

    if probes is not None:
        probes.modes(modes)
    if not mono:
        b = modes_of(projection(*transmitter,True)[0],True)
        peak = float(np.max(abs(b)))
        fixed = [currents(i,send) for i,send in enumerate(b)]
        if probes is not None:
            probes.incident(*transmitter)
            for i,x in enumerate(fixed):
                if x is not None:
                    probes.add_mode(i,x)
            probes.finish()
        del b

    def evaluate(r,pol):
        nonlocal peak
        out = np.zeros((len(r),2,2),complex)
        for lo in range(0,len(r),chunk):
            check(cancel)
            part = slice(lo,lo+chunk)
            if mono and probes is not None:
                probes.incident(r[part],pol[part])
            rhs,w = projection(r[part],pol[part],mono)
            same = mono and rhs is w
            if mono:
                b = modes_of(rhs,True)
                peak = max(peak,float(np.max(abs(b))))
            del rhs
            receive = None if same else modes_of(w,False)
            del w
            for i in range(len(z)):
                check(cancel)
                x = currents(i,b[i]) if mono else fixed[i]
                if x is None:
                    continue
                start = perf_counter()
                testing = b[-i]*len(z) if same else receive[i]
                out[part] += contract(testing,x,mono)
                if mono and probes is not None:
                    probes.add_mode(i,x)
                del testing
                stats.record('far_field',start)
            if mono and probes is not None:
                probes.finish()
            stats.notify('Solved angular samples',min(lo+chunk,len(r)),len(r))
            del receive
            if mono:
                del b
        out *= -1j*k/(4*np.pi)
        if not np.isfinite(out).all():
            raise ValueError("Nonfinite cyclic field")
        return out

    if mono and interpolate:
        from .angular import sample_modes
        out,samples = sample_modes(mesh.points,k,modes.profile,r,pol,evaluate,stats,cancel)
    else:
        out,samples = evaluate(r,pol),len(r)
    if modes.pair is not None:
        stats.modal.update(factors=len(factors),factor_bytes=sum(f.bytes for f in factors.values()))
    return (unfold(out) if mono else out),samples,len(used)


def plan(m,modes,k,looks,threads,high,mono,interpolate):
    """Memory for modal matrices, their factors, raw FFT slabs and wave batches."""
    from .angular import spherical_grid
    count,width = modes.index.shape
    size = count*width
    if interpolate and mono:
        nt,np_ = spherical_grid(m.points,k,modes.profile)
        looks = min(looks,nt*np_+17)
    chunk = max(1,min(looks,1_250_000//size))
    slab = min(width,max(8,4_194_304//size))
    work = max(width+3*slab,2*width+12*chunk)
    mem = int(110.e6+size*(work*16*1.15+700*threads))
    seconds = (1.+(5.e-7 if high else 2.e-7)*size*width+1.5e-10*count*width**3
               + 3.e-7*looks*size+1.4e-9*looks*size*width)
    if modes.pair is not None:
        # Budget unreduced LU storage plus the independent row and pair checks.
        mem += 64_000_000+size*100
        seconds *= 1.1+min(1.,16./width)
    return mem,seconds*4/min(threads,4)
