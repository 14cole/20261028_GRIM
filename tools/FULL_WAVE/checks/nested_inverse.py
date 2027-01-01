"""Experimental nested symmetric elimination using interpolative decompositions.

Use a frozen pre-join HODLR sector. Form a separate approximation solely as
a preconditioner. No tolerance is inferred from ranks or pivot sizes.
"""
from dataclasses import dataclass,field
from time import perf_counter
import numpy as np
from scipy.linalg import lu_factor,lu_solve,qr,solve_triangular
from scipy.sparse import csr_matrix


def couplings(node,fixed,active):
    """Gather a physical off-diagonal subblock after pruning its descendants."""
    out = np.empty((len(fixed),len(active)),np.complex64)
    first = node.lo
    for p in node.upper:
        hit = np.flatnonzero((fixed>=first)&(fixed<first+p.n))
        if len(hit):
            row = fixed[hit]-first
            col = active-node.mid
            if p.q is None:
                out[hit] = p.v[np.ix_(row,col)]
            else:
                out[hit] = p.q[row]@p.v[:,col]
        first += p.n
    assert first==node.mid
    return out


def samples(size,width,hold,rng):
    """Two independent signed buckets per source. A second map is for screening."""
    n = np.arange(size)
    sign = rng.choice([-1.,1.],size=(2,size)).astype(np.complex64)
    a = rng.integers(width,size=size)
    b = width+rng.integers(hold,size=size)
    return csr_matrix((sign.ravel(),(np.r_[a,b],np.tile(n,2))),shape=(width+hold,size))


def descend(node,omega,prior):
    """Exterior rows of each child applied to the same two sparse samples."""
    right = slice(node.mid,node.hi)
    if prior is None:
        prior = np.zeros((node.n,omega.shape[0]),np.complex64)
    li,ri = np.split(prior,[node.mid-node.lo])
    li,ri = li.copy(),ri.copy()
    test = omega[:,right]
    s = 0
    for p in node.upper:
        e = s+p.n
        src = omega[:,node.lo+s:node.lo+e]
        if p.q is None:
            li[s:e] += (test@p.v.T).T
            ri += (src@p.v).T
        else:
            li[s:e] += p.q@(test@p.v.T).T
            ri += p.v.T@(src@p.q).T
        s = e
    return li,ri


def interpolate(sketch,width,tolerance,method,stats):
    """Choose indices only from the training columns. Reject a poor validation."""
    n = len(sketch)
    train = sketch[:,:width]
    test = sketch[:,width:]
    if method in ('qr','real'):
        mat = train.T if method=='qr' else np.ascontiguousarray(train).view(np.float32).T
        R,idx = qr(mat,mode='r',pivoting=True,check_finite=False)
        mag = abs(R.diagonal())
        k = max(1,int(np.count_nonzero(mag>tolerance*mag[0])))
        if k<min(len(mat),int(n*.94)):
            z = solve_triangular(R[:k,:k],R[:k,k:],check_finite=False).T.astype('F',copy=False)
        else:
            stats.update(skip='rank',needed=k)
            return None
    elif method=='gram':
        # Full pivoting on the real row Gram matrix has the same pivot
        # metric as real QR in exact arithmetic. Require an independent
        # test as loss of precision here is quadratic in condition number.
        from scipy.linalg import blas,lapack
        train = np.ascontiguousarray(train).view(np.float32)
        if tolerance<2.e-3:
            train = train.astype(float)
        syrk = blas.get_blas_funcs('syrk',(train,))
        pstrf = lapack.get_lapack_funcs('pstrf',(train,))
        gram = syrk(1.,train.T,trans=1,lower=1)
        limit = float(tolerance**2*gram.diagonal().max())
        u,idx,k,why = pstrf(gram,lower=1,tol=limit,overwrite_a=True)
        idx -= 1
        if why<0 or not k or k>=min(2*width,int(n*.94)):
            stats.update(skip='rank',needed=int(k))
            return None
        z = solve_triangular(u[:k,:k],u[k:,:k].T,lower=True,trans='T',check_finite=False)
        z = np.asarray(z.T,np.complex64)
    elif method=='id':
        from scipy.linalg.interpolative import interp_decomp
        k,idx,v = interp_decomp(np.array(train.T,complex),tolerance,rand=False)
        if k==0 or k>=min(width,int(n*.94)):
            stats.update(skip='rank',needed=k)
            return None
        z = np.asarray(v.T,np.complex64)
    elif method=='lu':
        # A cheaper nonsymmetric row selection via elimination on mixed columns.
        import warnings
        from scipy.linalg import LinAlgWarning
        with warnings.catch_warnings():
            # Rank deficiency of the sketch is expected. Use only pivots
            # preceding the first zero. Test on independent columns.
            warnings.simplefilter('ignore',LinAlgWarning)
            u,swaps = lu_factor(train,check_finite=False)
        diag = abs(u.diagonal())
        above = np.flatnonzero(diag>tolerance*diag.max())
        k = max(1,int(above.max(initial=0))+1)
        zero = np.flatnonzero(diag==0.)
        if len(zero):
            k = min(k,int(zero[0]))
        if not k or k>=min(width,int(n*.94)):
            stats.update(skip='rank',needed=k)
            return None
        idx = np.arange(n)
        for i,j in enumerate(swaps):
            idx[i],idx[j] = idx[j],idx[i]
        z = solve_triangular(u[:k,:k],u[k:,:k].T,lower=True,trans='T',unit_diagonal=True,
                             check_finite=False).T
    else:
        raise ValueError(method)
    s,c = idx[:k],idx[k:]
    residual = test[c]-z@test[s]
    rms = np.linalg.norm(residual)/max(np.linalg.norm(test),1.e-30)
    stats.update(max_coef=float(abs(z).max()),validation=float(rms),needed=int(k))
    if not rms<5.*tolerance or not stats['max_coef']<12.:
        stats['skip'] = 'held rows'
        return None
    return s,c,z


def eliminate(matrix,s,c,z):
    """Congruence followed by a local Schur complement. No adjoints in the reaction."""
    a = matrix[np.ix_(s,s)]
    b = matrix[np.ix_(c,s)]
    q = matrix[np.ix_(c,c)]
    w = b-z@a
    q -= z@b.T
    q -= w@z.T
    lu = lu_factor(np.asfortranarray(.5*(q+q.T)),overwrite_a=True,check_finite=False)
    y = lu_solve(lu,w,check_finite=False)
    reduced = a-w.T@y
    return .5*(reduced+reduced.T),lu,y


@dataclass
class Nest:
    children: list = field(default_factory=list)
    order: np.ndarray | None = None
    lu: tuple | None = None
    transfer: tuple | None = None
    precision: object = np.complex64

    def storage(self):
        a = self.order.nbytes
        if self.lu is not None:
            a += sum(d.nbytes for d in self.lu)
        if self.transfer is not None:
            a += sum(d.nbytes for d in self.transfer)
        return a+sum(child.storage() for child in self.children)

    def gather(self,x):
        for child in self.children:
            child.gather(x)
        if self.transfer is not None:
            s,c,z,y = self.transfer
            b = x[self.order[s]]
            right = x[self.order[c]]-z@b
            x[self.order[s]] = b-y.T@right
            x[self.order[c]] = lu_solve(self.lu,right,check_finite=False)
        elif self.lu is not None:
            x[self.order] = lu_solve(self.lu,x[self.order],check_finite=False)

    def scatter(self,x):
        if self.transfer is not None:
            s,c,z,y = self.transfer
            a = self.order[s]
            b = self.order[c]
            x[b] -= y@x[a]
            x[a] -= z.T@x[b]
        for child in self.children:
            child.scatter(x)

    def solve(self,b,cancel=None):
        x = np.array(b,self.precision)
        self.gather(x)
        self.scatter(x)
        return x


def fit(root,width,hold,tolerance,method,*,max_front=4920,seed=291,trace=None,promote=False):
    """Use the original reciprocal sibling interactions and inherited active indices."""
    log = dict(sample=0.,front=0.,interpolate=0.,eliminate=0.,nodes=[],largest=0)
    rng = np.random.default_rng(seed)
    omega = samples(root.n,width,hold,rng)

    def visit(node,prior):
        tick = perf_counter()
        inv = Nest(precision=complex if promote else np.complex64)
        stats = dict(first=node.lo,size=node.n)
        if node.children is None:
            phys = np.arange(node.lo,node.hi)
            mat = node.diag
        else:
            pairs = descend(node,omega,prior)
            log['sample'] += perf_counter()-tick
            (u,a,ta),(v,b,tb) = [visit(child,y) for child,y in zip(node.children,pairs)]
            del pairs
            inv.children = [ta,tb]
            tick = perf_counter()
            phys = np.r_[u,v]
            if len(phys)>max_front:
                raise ValueError(f'Nested front too large for trial ({len(phys)})')
            w = couplings(node,u,v)
            mat = np.block([[a,w],[w.T,b]])
            del a,b,w
        inv.order = phys
        if promote:
            mat = np.asarray(mat,dtype=complex)
        if len(phys)>max_front:
            raise ValueError(f'Nested front too large for trial ({len(phys)})')
        log['largest'] = max(log['largest'],len(phys))
        log['front'] += perf_counter()-tick
        stats['active'] = len(phys)
        tick = perf_counter()
        if prior is None:
            inv.lu = lu_factor(mat,check_finite=False)
            log['eliminate'] += perf_counter()-tick
            stats['kept'] = 0
        else:
            ans = interpolate(prior[phys-node.lo],width,tolerance,method,stats)
            log['interpolate'] += perf_counter()-tick
            if ans is not None:
                s,c,z = ans
                if promote:
                    z = z.astype(complex)
                tick = perf_counter()
                mat,inv.lu,y = eliminate(mat,s,c,z)
                inv.transfer = s,c,z,y
                phys = phys[s]
                log['eliminate'] += perf_counter()-tick
            stats['kept'] = len(phys)
        log['nodes'].append(stats)
        if trace is not None:
            trace(stats)
        return phys,mat,inv

    _,_,tree = visit(root,None)
    return tree,log
