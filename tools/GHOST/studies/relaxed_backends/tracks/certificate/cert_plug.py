"""Harness plugin: relaxed H-matrix backend (snapshot of the loosen track's plug.py) + field certificate.

--param tol=1e-7 (and any loosen parameter)   relaxed backend
--param cert=PATH.json     run the certificate, write its evidence
--param rows=128           exact rows drawn per polarization
--param mode=sample|stream|both   sampled certificate, or a streamed exact residual (n^2 coefficients, nothing stored)
--param skeleton=16        ranks per far list of the embedded remainder estimate (0: off); control variate and correction
--param rounds=1           1: random columns, 2: pivoted second round of the skeleton
--param seed=0
"""
import importlib.util, json, sys, time
from pathlib import Path
import numpy as np
import scipy.linalg as la
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import certificate as C

CONTEXT = {}
EVIDENCE = []


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE/(name+'.py'))
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module; spec.loader.exec_module(module)
    return module


def density_maps(mesh, n, kw, chunk=256):
    """Sparse solution-to-density maps of the field projection."""
    from scipy import sparse
    nn = len(mesh.nodes)
    def mapping(builder):
        parts = []
        for start in range(0, n, chunk):
            stop = min(n, start+chunk)
            unit = np.zeros((n, stop-start), complex); unit[np.arange(start, stop), np.arange(stop-start)] = 1
            parts.append(sparse.csc_matrix(builder(unit)))
        return sparse.hstack(parts).tocsr().T.tocsr()
    maps = [(mapping(kw.get('density_builder') or (lambda s: s[:nn])), kw.get('potential', 'SLP'), kw.get('element_mask'))]
    if kw.get('second_potential') is not None:
        maps.append((mapping(kw.get('second_density_builder') or (lambda s: s[nn:])), kw['second_potential'], kw.get('second_element_mask')))
    return maps


def receive(mesh, k0, angles, maps):
    from ghost_backend.twod.assembly.kernels import incident_loads
    total = 0
    for transpose, kind, mask in maps:
        u, dn = incident_loads(mesh, k0, angles, want_u=kind == 'SLP', want_dn=kind == 'DLP', element_mask=mask, retain_projection=False)
        total = total + transpose @ (u if kind == 'SLP' else dn)
    return total


def fetch_rows(oracle, rows, n):
    step = max(1, (16*1024**2//24)//n)
    return np.vstack([oracle.get_with_error(rows[i:i+step], np.arange(n))[0] for i in range(0, len(rows), step)])


def streamed_product(oracle, basis, checkpoint, tile=512):
    """Exact A @ basis; one tile per worker is alive at a time."""
    from ghost_backend.compressed.hmatrix import _run
    n = len(basis); width = (16*1024**2//24)//tile
    out = np.zeros(basis.shape, complex)
    blocks = [(a, min(n, a+tile), c, min(n, c+width)) for a in range(0, n, tile) for c in range(0, n, width)]
    def part(block, check):
        a, b, c, d = block
        return oracle.get_with_error(np.arange(a, b), np.arange(c, d))[0] @ basis[c:d]
    def store(index, value):
        out[blocks[index][0]:blocks[index][1]] += value
    _run([lambda check, t=t: part(t, check) for t in blocks], store, checkpoint)
    return out


def list_correction(op, x, count, seed, checkpoint, cache, yr, xr):
    """(A~ - A) x~ of the compressed lists, estimated from a few fresh rows/columns per list."""
    from ghost_backend.compressed.hmatrix import _run
    result = np.zeros(x.shape, complex); used = [0]
    if cache:   # later angle batches reuse the skeletons
        for rows, cols, P, R in cache:
            result[rows] -= P @ (R @ x[cols])
        return result, 0
    def part(index, row, check):
        rows, cols = op.order[row.start:row.stop], op.order[row.columns]
        def fetch(r, c):
            r, c = np.asarray(r), np.asarray(c); out = np.empty((len(r), len(c)), complex)
            width = max(1, (16*1024**2//24)//len(r))
            for a in range(0, len(c), width):
                # the oracle wants sorted distinct ids
                rr, cc = np.argsort(rows[r]), np.argsort(cols[c[a:a+width]])
                out[np.ix_(rr, a+cc)] = op.oracle.get_with_error(rows[r][rr], cols[c[a:a+width]][cc])[0]
            return out
        P, R, cost = C.remainder_skeleton(fetch, row.u, row.v, count, np.random.default_rng((seed, index)), int(CONTEXT.get('rounds', 1)),
                                             row_weight=yr[rows], column_weight=xr[cols])
        return (rows, cols, P, R), P @ (R @ x[cols]), cost
    def store(index, value):
        entry, z, cost = value
        cache.append(entry); result[entry[0]] -= z; used[0] += cost
    _run([lambda check, i=i, row=row: part(i, row, check) for i, row in enumerate(op.far)], store, checkpoint)
    return result, used[0]


def _basis(value, tol=1e-13):
    """Orthonormal Q, coefficients C with value = Q C (rows scaled for the rank decision)."""
    scale = np.max(abs(value), axis=1); scale[scale == 0] = 1.
    from ghost_backend.execution.options import single_thread_blas
    with single_thread_blas():
        q, r, piv = la.qr(value/scale[:, None], mode='economic', pivoting=True)
    d = abs(np.diag(r)); k = int(np.count_nonzero(d > tol*d[0]))
    c = np.empty((k, value.shape[1]), complex); c[:, piv] = r[:k]
    return scale[:, None]*q[:, :k], c


def certify_batch(factor, x, rhs, p):
    ctx = CONTEXT; op = factor.a; n = op.n
    start = ctx['done']; angles = ctx['angles'][start:start+rhs.shape[1]]; ctx['done'] += rhs.shape[1]
    ev = ctx['evidence']
    def clock(name, t):
        ev['seconds'][name] = ev['seconds'].get(name, 0.)+time.perf_counter()-t[0]
        ev['cpu_seconds'][name] = ev['cpu_seconds'].get(name, 0.)+time.process_time()-t[1]
    now = lambda: (time.perf_counter(), time.process_time())
    t = now()
    if ctx.get('maps') is None: ctx['maps'] = density_maps(ctx['mesh'], n, ctx['kw'])
    G = receive(ctx['mesh'], ctx['k0'], angles, ctx['maps'])
    fields = np.einsum('ij,ij->j', G, x)
    q, c = _basis(G)
    clock('functionals', t); t = now()
    yq = factor.inverse(q, trans=1)
    y = yq @ c
    clock('adjoint', t); t = now()
    retained = rhs - op.matmul(x)
    clock('retained_residual', t)
    ev['adjoint_rank'] = max(ev.get('adjoint_rank', 0), q.shape[1])
    if p['mode'] in ('sample', 'both'):
        t = now()
        if ctx.get('certificate') is None:
            weight = np.sqrt(np.mean(abs(y/abs(fields))**2, axis=1))*op.row_norm
            sample = C.sample_rows(n, int(p['rows']), op.order, weight, rng=np.random.default_rng(int(p['seed'])))
            before = op.oracle.entries
            exact = fetch_rows(op.oracle, sample.rows, n)
            ev['sample_coefficients'] = op.oracle.entries-before
            ev['sample_fraction'] = ev['sample_coefficients']/n**2
            ctx['certificate'] = C.FieldCertificate(sample, exact)
            clock('exact_rows', t); t = now()
        ctx['certificate'].add(fields, x, y, rhs, retained_residual=retained)
        clock('estimate', t)
        # the exact validation rows the operator already keeps: no new coefficient
        if ctx.get('free') is None:
            ids = np.sort(op.sample_rows)[:2*(len(op.sample_rows)//2)]; free = C.existing_rows(ids, op.order, n)
            ctx['free'] = C.FieldCertificate(free, lambda v, op=op, m=len(ids): op.sample_values[:m] @ v[op.order])
        ctx['free'].add(fields, x, y, rhs, retained_residual=retained)
        if int(p['skeleton']):
            t = now()
            xq, xc = _basis(x)
            cache = ctx.setdefault('skeletons', [])
            part, used = list_correction(op, xq, int(p['skeleton']), 1+int(p['seed']), factor.checkpoint, cache,
                np.sqrt(np.mean(abs(y/abs(fields))**2, axis=1)), np.sqrt(np.mean(abs(x)**2, axis=1)))
            ev['skeleton_bytes'] = int(sum(P.nbytes+R.nbytes for _, _, P, R in cache))
            part = part @ xc
            ev['skeleton_fraction'] = ev.get('skeleton_fraction', 0.)+used/n**2
            clock('skeleton', t)
            if ctx.get('controlled') is None: ctx['controlled'] = C.FieldCertificate(ctx['certificate'].sample, ctx['certificate'].product)
            ctx['controlled'].add(fields, x, y, rhs, retained_residual=retained, operator_estimate=part)
    if p['mode'] in ('stream', 'both'):
        t = now()
        xq, xc = _basis(x)
        residual = rhs - streamed_product(op.oracle, xq, factor.checkpoint) @ xc
        ev['stream_basis'] = xq.shape[1]
        clock('stream', t)
        ctx['stream'].append(C.dual_correction(y, residual))
    ctx['fields'].append(fields)


def install(a):
    p = dict(rows='128', mode='sample', seed='0', skeleton='0', rounds='1'); p.update(a.param)
    _load('loosen_plug').install(a)
    if 'cert' not in p: return
    from ghost_backend.twod import fields as F
    from ghost_backend.linalg import sweep
    import atexit
    solve_fields, solve_sweep = F._solve_fields, sweep.solve
    def _solve_fields(mesh, matrix, k0, angles, rhs_builder, diagnostics, label, **kw):
        CONTEXT.clear()
        CONTEXT.update(rounds=p['rounds'], mesh=mesh, k0=k0, angles=np.asarray(angles, float), kw=kw, done=0, fields=[], stream=[],
                       evidence=dict(polarization=('TE', 'TM')[len(EVIDENCE) % 2], n=matrix.shape[0], label=label, seconds={}, cpu_seconds={}))
        out = solve_fields(mesh, matrix, k0, angles, rhs_builder, diagnostics, label, **kw)
        ev = CONTEXT['evidence']; f = np.concatenate(CONTEXT['fields'])
        ev['projection_check'] = float(abs(f-out[1]).max()/abs(f).max())
        if CONTEXT.get('certificate') is not None:
            ev['report'] = {str(d): CONTEXT['certificate'].report(depth=d) for d in (30., 40., 60.)}
            _, alg, signed, stderr, inc, _ = CONTEXT['certificate'].arrays()
            ev['algebraic'] = [[v.real, v.imag] for v in alg]; ev['stderr'] = stderr.tolist(); ev['incoherent'] = inc.tolist()
            ev['signed'] = [[v.real, v.imag] for v in signed]
        if CONTEXT.get('free') is not None:
            ev['free_report'] = {str(d): CONTEXT['free'].report(depth=d) for d in (30., 40., 60.)}
        if CONTEXT.get('controlled') is not None:
            ev['controlled_report'] = {str(d): CONTEXT['controlled'].report(depth=d) for d in (30., 40., 60.)}
            _, alg, signed, stderr, inc, cor = CONTEXT['controlled'].arrays(); alg = alg+cor
            ev['controlled_algebraic'] = [[v.real, v.imag] for v in alg]
        if CONTEXT['stream']:
            s = np.concatenate(CONTEXT['stream']); ev['stream'] = [[v.real, v.imag] for v in s]
        ev['fields'] = [[v.real, v.imag] for v in f]
        ev['operator'] = {k: matrix.evidence.get(k) for k in ('coefficient_fraction', 'retained_bytes', 'tolerance', 'max_rank')}
        EVIDENCE.append(ev); CONTEXT.clear()
        return out
    def solve(factor, rhs, *args, **kw):
        x = solve_sweep(factor, rhs, *args, **kw)
        if CONTEXT: certify_batch(factor, x, np.asarray(rhs), p)
        return x
    F._solve_fields, sweep.solve = _solve_fields, solve
    atexit.register(lambda: Path(p['cert']).write_text(json.dumps(EVIDENCE)))
