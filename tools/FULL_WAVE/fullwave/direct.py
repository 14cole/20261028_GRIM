"""Direct solution of symmetry blocks and checked multi-look reconstruction."""
from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
import warnings
import math

import numpy as np
from scipy.linalg import lu_factor, lu_solve, LinAlgWarning

from .topology import check
from .assembly import reduce_rows
from .disk import Matrix, Factors


@dataclass
class Stats:
    seconds: dict = field(default_factory=dict)
    residual: float = 0.
    minimum_pivot: float = 1.
    solved_columns: int = 0
    incident_columns: int = 0
    rhs_error: float = 0.
    corrections: int = 0
    fallbacks: int = 0
    factors: list = field(default_factory=list)
    factor_detail: list = field(default_factory=list)
    modal: dict | None = None
    angular: dict | None = None
    axial: dict | None = None
    wave_cache: dict | None = None
    projection_groups: list = field(default_factory=list)
    scratch_io: dict | None = None
    hierarchy: object = None
    hierarchy_bytes: int = 0
    piece_bytes: int = 0
    alerts: list = field(default_factory=list)
    progress: object = None
    started: float = field(default_factory=perf_counter)
    last: float = field(default_factory=perf_counter)

    def notify(self,stage,done,total,stored=0,*,force=False):
        if not self.progress:
            return
        now = perf_counter()
        if not force and now-self.last<30.:
            return
        self.last = now
        text = f"{stage} {done:,} of {total:,} after {now-self.started:.1f} s"
        if stored:
            text += f", {stored/1.e9:.2f} GB of matrix blocks"
        self.progress(text)

    def record(self, name, start):
        self.seconds[name] = self.seconds.get(name, 0.)+perf_counter()-start


def _residual(z,b,x,cancel):
    """Check every solved right-hand side against the original double matrix."""
    error = np.empty_like(b,order='F')
    n,m = b.shape
    step = max(48,min(n,320_000_000//(n*m)))
    if isinstance(z,Matrix):
        step = min(step,slab_rows(n))
    for start in range(0,n,step):
        check(cancel)
        tile = slice(start,start+step)
        error[tile] = b[tile]-z[tile]@x
    denom = np.maximum(np.linalg.norm(b,axis=0),1.e-100)
    return error, float(np.max(np.linalg.norm(error,axis=0)/denom))


def factor_and_solve(z,b,stats,cancel=None,precision='double',panel=256):
    """Solve with pivoting and a residual checked in the original precision."""
    from .blocked import decompose, substitute, UnsupportedABI
    n = len(z)
    use_single = precision=='mixed' or (precision=='auto' and n>=2048)
    if z.dtype!=np.complex128 or z.shape!=(n,n) or b.ndim!=2 or b.shape[0]!=n:
        raise ValueError("Invalid current matrix or incident field dimensions")
    check(cancel)
    stats.solved_columns += b.shape[1]
    for single in ([True,False] if use_single else [False]):
        tic = perf_counter()
        disk = isinstance(z,Matrix)
        builtin = False
        if disk:
            token = len(z.files.opened)
            try:
                work = Factors(z,single,panel,cancel)
            except ValueError:
                z.files.close(token)
                if not single:
                    raise
                stats.fallbacks += 1
                continue
        else:
            work = np.empty(z.shape,dtype=np.complex64 if single else complex,order='F')
            for col in range(0,n,512):
                check(cancel)
                work[:,col:col+512] = z[:,col:col+512]
            check(cancel)
            builtin = precision=='scipy' or n<768
            if not builtin:
                try:
                    piv = decompose(work,panel,cancel)
                except UnsupportedABI:
                    builtin = True
                except ValueError:
                    if not single:
                        raise
                    del work
                    stats.fallbacks += 1
                    continue
            if builtin:
                with warnings.catch_warnings():
                    warnings.simplefilter('error', LinAlgWarning)
                    try:
                        work,piv = lu_factor(work,overwrite_a=True,check_finite=False)
                    except LinAlgWarning as error:
                        if single:
                            del work
                            stats.fallbacks += 1
                            continue
                        raise ValueError("Singular current system. Check duplicate faces, gaps and frequency") from error
        stats.record('factor',tic)
        diag = work.diagonal if disk else np.abs(work.diagonal())
        pivot = float(diag.min()/diag.max())
        stats.minimum_pivot = min(stats.minimum_pivot,pivot)
        stats.factors.append(('single' if single else 'double')+('-disk' if disk else '-scipy' if builtin else '-blocked'))
        residual = b
        x = None
        for i in range(4 if single else 1):
            check(cancel)
            tic = perf_counter()
            if disk:
                dx = work.solve(residual,cancel)
            elif builtin:
                dx = lu_solve((work,piv),np.asarray(residual,dtype=work.dtype),check_finite=False)
            else:
                dx = substitute(work,piv,residual,cancel=cancel)
            if i==0:
                x = dx.astype(complex,copy=False)
            else:
                x += dx
                stats.corrections += 1
            del dx
            stats.record('solve',tic)
            tic = perf_counter()
            residual,err = _residual(z,b,x,cancel)
            stats.record('residual',tic)
            if np.isfinite(err) and err<=(5.e-10 if single else 1.e-7):
                if disk:
                    z.files.close(token)
                stats.residual = max(stats.residual,err)
                return x
            if not np.isfinite(err) or err>1.:
                break
        if disk:
            z.files.close(token)
        del work,residual,x
        if single:
            stats.fallbacks += 1
    raise ValueError(f"Unreliable linear solve. Maximum relative residual {err:.3g}")


def contract(receive, currents, mono=True):
    """Bilinear reaction. Last two indices are receive then transmit."""
    w = receive.reshape(len(receive), -1, 2)
    x = currents.reshape(len(currents), -1, 2)
    if mono:
        return np.einsum('nli,nlj->lij', w, x)
    if x.shape[1] != 1:
        raise ValueError("Bistatic calculation requires one incident direction")
    return np.einsum('nli,nj->lij', w, x[:, 0], optimize=True)


def row_plan(blocks):
    """Use one physical test per orbit even for multidimensional representations.

    For an invariant operator Z and lifts Pᵢ of a repeated sector, Z Pᵢ =
    Pᵢ A for the same reduced matrix A. Any signed unit row of any Pᵢ
    supplies a row of A. Choosing the smallest index across all the lifts
    permits the sectors to share the raw test.
    """
    source, plans = [], []
    for q in blocks:
        size = len(q.rows)
        n = q.lifts[0].shape[0]
        row = np.full(size, n, dtype=int)
        which = np.empty(size, dtype=int)
        sign = np.empty(size)
        for i,p in enumerate(q.lifts):
            c = p.tocsc()
            c.sort_indices()
            if np.any(np.diff(c.indptr)==0):
                raise ValueError("Empty symmetry orbit")
            start = c.indptr[:-1]
            take = c.indices[start]<row
            which[take] = i
            sign[take] = c.data[start[take]]
            row[take] = c.indices[start[take]]
        source.append(row)
        plans.append((row, which, sign))
    return np.unique(np.concatenate(source)), plans


def support_points(operator):
    """Center of the supporting triangle halves for each current coefficient."""
    if hasattr(operator,'locations'):
        # Nonradiating volume edges in a prism layer have no surface halves.
        return operator.locations
    xyz = np.zeros((operator.size, 3))
    mass = np.zeros(operator.size)
    for op in getattr(operator, 'ops', [operator]):
        points = np.repeat(op.t.mean(1),3,axis=0)
        if op.both:
            points = np.tile(points,(2,1))
        a = abs(op.map).T
        xyz += a @ points
        mass += a @ np.ones(len(points))
    if not np.all(mass>0.):
        raise ValueError("Current without a supporting face")
    return xyz/mass[:,None]


def cluster_rows(operator,raw):
    """Put halves with a shared test triangle on the same worker when possible."""
    from scipy.spatial import cKDTree
    tree = cKDTree(support_points(operator)[raw],leafsize=8)
    return raw[tree.indices]


def slab_rows(n):
    """Keep one raw work slab under about 128 MiB at typical sizes."""
    return min(2048, max(64, 8_388_608//n))


def assemble(operator, blocks, threads, cancel, stats, files=None):
    raw, plans = row_plan(blocks)
    if files is None and len(blocks)==1 and len(raw)==operator.size:
        start = perf_counter()
        z = operator.submatrix(raw, threads=threads, cancel=cancel)
        stats.record('assembly', start)
        return [z]
    out = [np.empty((len(q.rows),len(q.rows)),complex) if files is None
           else Matrix(len(q.rows),files) for q in blocks]
    raw = cluster_rows(operator,raw)
    position = np.full(operator.size,-1,dtype=int)
    position[raw] = np.arange(len(raw))
    plans = [(position[row],which,sign) for row,which,sign in plans]
    size = slab_rows(operator.size)
    for lo in range(0, len(raw), size):
        check(cancel)
        selected = raw[lo:lo+size]
        start = perf_counter()
        matrix = operator.submatrix(selected, threads=threads, cancel=cancel)
        stats.record('assembly', start)
        start = perf_counter()
        for z, q, (row, which, sign) in zip(out, blocks, plans):
            keep = (row>=lo) & (row<lo+len(selected))
            for i, p in enumerate(q.lifts):
                check(cancel)
                dest = np.flatnonzero(keep & (which==i))
                if len(dest):
                    ix = row[dest]-lo
                    scatter = np.zeros(len(selected),dtype=np.int32)
                    if files is None:
                        scatter[ix] = (dest+1)*sign[dest]
                        reduce_rows(matrix,p,threads,cancel,z,scatter)
                    else:
                        scatter[ix] = (np.arange(len(dest))+1)*sign[dest]
                        buf = np.empty((len(dest),len(q.rows)),complex)
                        reduce_rows(matrix,p,threads,cancel,buf,scatter)
                        z.put(dest,buf)
                        del buf
        del matrix
        stats.record('reduction', start)
        stats.notify('Assembled test rows',lo+len(selected),len(raw))
    return out


def rhs_subset(b, cancel, tolerance=2.e-10, *, sketch=True):
    """Pivoted QR on signed sums of test functions, followed by a full residual test.

    Return selected actual incident fields and coefficients to reconstruct
    the others. An inaccurate or expensive compression falls back to the
    original columns without a change in the requested angular grid.
    """
    from scipy.linalg import qr, solve_triangular
    n,count = b.shape
    if count<64 or n<160 or not tolerance:
        return b, None, 0.
    # Cap QR work for nonsmooth collections. Try the subset only when it
    # predicts enough redundant right-hand sides to pay for the check.
    check(cancel)
    rows = min(n, 384, max(72, math.ceil(.7*count)))
    rng = np.random.default_rng(14053)
    if sketch:
        from scipy.sparse import csr_matrix
        # Random row samples can miss tips and isolated components. Include
        # every row once with an independent sign in a CountSketch.
        reduction = csr_matrix((rng.choice([-1.,1.],n),
                                (rng.integers(rows,size=n),np.arange(n))),shape=(rows,n))
        sample = reduction @ b
    else:
        sample = b[rng.choice(n,rows,replace=False)]
    r,piv = qr(sample,mode='r',pivoting=True,check_finite=False,overwrite_a=True)
    diag = np.abs(np.diag(r))
    rank = int(np.count_nonzero(diag>tolerance*.03*diag.max()))
    if rank==0 or rank>=min(int(.75*count),rows-12):
        return b, None, 0.
    check(cancel)
    coeff = solve_triangular(r[:rank,:rank],r[:rank,rank:],check_finite=False)
    basis = np.asfortranarray(b[:,piv[:rank]])
    peak = 0.
    for start in range(0,count-rank,128):
        check(cancel)
        target = b[:,piv[rank+start:rank+start+128]]
        delta = basis@coeff[:,start:start+128]-target
        peak = max(peak,float(np.max(np.linalg.norm(delta,axis=0)/
                                  np.maximum(np.linalg.norm(target,axis=0),1.e-100))))
        if peak>tolerance:
            return b, None, 0.
    return basis, (piv,coeff), peak


def expand_rhs(x, subset, cancel):
    if subset is None:
        return x
    piv, coeff = subset
    count = x.shape[1]
    out = np.empty((len(x),len(piv)),complex,order='F')
    out[:,piv[:count]] = x
    for start in range(0,len(piv)-count,128):
        check(cancel)
        out[:,piv[count+start:count+start+128]] = x@coeff[:,start:start+128]
    return out


def _reduce_and_solve(operator,q,z,identity,b,w,*,threads,mono,cancel,stats,compress_rhs,
                      precision,factor=None,observe=None,correct=None):
    def project(p, data):
        if identity:
            return data
        return reduce_rows(data.T,p,threads,cancel).T
    tic = perf_counter()
    if identity:
        rhs = b
    else:
        rhs = np.empty((len(q.rows), b.shape[1]*len(q.lifts)), complex, order='F')
        for target,p in zip(np.split(rhs,len(q.lifts),axis=1),q.lifts):
            reduce_rows(b.T,p,threads,cancel,target.T)
        rhs /= q.multiplicity[:, None]
    # Exact parity zeros occur at principal planes. Discard only
    # columns at roundoff relative to the original excitation.
    nonzero = np.max(abs(rhs),axis=0)>np.max(abs(b))*2.e-13
    stats.record('projection',tic)
    if not nonzero.any():
        # A zero incident sector can still receive a correction from
        # probes that are not arranged on complete symmetry orbits.
        if correct is not None:
            for i,p in enumerate(q.lifts):
                correct(i,project(p,w))
        return 0.
    tic = perf_counter()
    active = rhs if nonzero.all() else rhs[:,nonzero]
    stats.incident_columns += active.shape[1]
    select = len(q.rows)>=1400 if compress_rhs is None else compress_rhs
    basis,reconstruction,error = rhs_subset(active,cancel,2.e-10 if select else 0.)
    stats.rhs_error = max(error,stats.rhs_error)
    stats.record('selection',tic)
    if factor is not None:
        x_small = z.solve(basis,stats,cancel,factor)
    else:
        x_small = factor_and_solve(z,basis,stats,cancel,precision)
    del basis,active
    tic = perf_counter()
    x_active = expand_rhs(x_small,reconstruction,cancel)
    if nonzero.all():
        x = x_active
    else:
        x = np.zeros_like(rhs,order='F')
        x[:,nonzero] = x_active
    del x_small,x_active,reconstruction,rhs
    stats.record('expansion',tic)
    tic = perf_counter()
    result = 0.
    for i,(p,u) in enumerate(zip(q.lifts,np.split(x,len(q.lifts),axis=1))):
        receive = project(p,w)
        result += contract(receive,u,mono)
        if correct is not None:
            correct(i,receive)
        del receive
        if observe is not None:
            observe(p,u)
    stats.record('far_field',tic)
    return result


def solve_blocks(operator, blocks, b, w, *, threads, mono=True, cancel=None, stats=None,
                 compress_rhs=True, precision='double', files=None, hierarchy=None,
                 wave_batch=None, looks=None, observe=None,constraints=None):
    """Build each factor once. Limit active incident fields for large sweeps."""
    stats = stats or Stats()
    if wave_batch is None:
        looks = w.shape[1]//2
    result = np.zeros((looks,2,2),complex)
    if hierarchy is None:
        matrices = assemble(operator,blocks,threads,cancel,stats,files=files)
    else:
        if hierarchy.get('axial'):
            from .axial import assemble_stream
        else:
            from .hierarchy import assemble_stream
        matrices = assemble_stream(operator,blocks,threads,cancel,stats,hierarchy,files)
    chunk = looks if wave_batch is None or hierarchy is None else hierarchy['chunk']
    wave_cache = None
    spool = matrices[0].cfg.spool if hierarchy is not None else None
    if wave_batch is not None and chunk>=looks:
        b,w = wave_batch(slice(None))
    elif (wave_batch is not None and files and len(blocks)>1 and hierarchy is not None
          and hierarchy.get('cache_waves') is not False):
        from .disk import WaveStore
        wave_batch = wave_cache = WaveStore(spool,wave_batch,stats)
    identity = len(blocks)==1 and len(blocks[0].rows)==operator.size
    grouped = (chunk<looks and mono and constraints is None and hierarchy.get('symmetric')
               and hierarchy.get('projection_looks',0)>chunk)
    if grouped:
        from .projection import sector
        peak = max(len(q.rows) for q in blocks)
    # Free smaller sectors before creating the largest factor.
    sequence = sorted(range(len(blocks)),key=lambda i:len(blocks[i].rows))
    for step,idx in enumerate(sequence):
        check(cancel)
        q = blocks[idx]
        stats.notify('Solving block',step+1,len(blocks),stats.piece_bytes,force=True)
        z,matrices[idx] = matrices[idx],None
        factor = None
        if hierarchy is not None:
            z.cfg.budget.enter('factorization',hierarchy.get('factor_allocate',hierarchy['allocate']))
            factor = z.factor(stats,cancel)
            z.cfg.budget.enter('substitution',hierarchy.get('solve_allocate',hierarchy['allocate']))
            if hierarchy.get('correction_cache_bytes'):
                factor.cache_bytes = hierarchy['correction_cache_bytes']
        if constraints is not None:
            constraints.begin(z,q,factor,stats,cancel,identity)
        if grouped:
            log = sector(z,factor,q,chunk,wave_batch,operator.size,peak,result,threads,
                         cancel,compress_rhs,stats,observe,hierarchy['projection_looks'])
            stats.projection_groups.append(log)
        else:
            for start in range(0,looks,chunk):
                check(cancel)
                sl = slice(start,min(looks,start+chunk))
                if chunk<looks:
                    b,w = wave_batch(sl)
                if constraints is not None and step==0:
                    constraints.source(sl,b)
                result[sl] += _reduce_and_solve(operator,q,z,identity,b,w,threads=threads,mono=mono,
                                                cancel=cancel,stats=stats,compress_rhs=compress_rhs,
                                                precision=precision,factor=factor,
                                                correct=None if constraints is None else constraints.receiver(sl),
                                                observe=None if observe is None else observe(sl))
                stats.notify(f'Block {step+1} solved directions', min(looks,start+chunk),looks)
                if chunk<looks:
                    del b,w
        if constraints is not None:
            constraints.release()
        if factor is not None:
            z.cfg.budget.finish_factor(factor)
            del factor
        if isinstance(z,Matrix):
            z.fp.close()
        del z
    if wave_cache is not None:
        wave_cache.release()
    if spool is not None:
        stats.scratch_io = spool.report()
        if spool.live:
            raise ValueError("Incomplete release of temporary matrix blocks")
        if stats.hierarchy.bytes:
            raise ValueError("Incomplete release of resident matrix blocks")
    if constraints is not None:
        constraints.apply(result,mono)
    result *= -1j*operator.k0/(4*np.pi)
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite scattered field")
    return result
