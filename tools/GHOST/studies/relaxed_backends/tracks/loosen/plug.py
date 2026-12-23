"""Relax the production H-matrix backend from one parameter ``tol``.

Every accuracy constant of the hierarchical path is derived from ``tol``; each
can be overridden with --param NAME=VALUE. ``--param tol=prod`` patches nothing
(only the optional tracing), ``tol=1e-12`` derives the production values.

Name     default                         constant
tol      required                        hmatrix.TOLERANCE (per-list Frobenius tolerance)
gate     10 tol                          hmatrix.OPERATOR_ERROR_LIMIT
solve    tol                             SOLVE_BACKWARD_ERROR_LIMIT, DENSE_LINEAR_BACKWARD_ERROR_MAX
refine   .01 tol (3e-15 at tol<=1e-12)   REFINEMENT_BACKWARD_ERROR
pre      10 tol, at least 1e-8           PRECONDITIONER_TOLERANCE (and the 'dielectric' initial value)
upgrade  pre, i.e. no upgrade             UPGRADED_PRECONDITIONER_TOLERANCE; the 2e-10 rebuild becomes pre/50
rhs      .01 tol, at least 2e-15         RHS basis threshold (its check: 5 times that)
floor    .01 tol, at least 1e-14         rank floors of _leading_columns and _solve
srows    64 (production: one per leaf)   exact sample rows kept per polarization
svd      production                      final SVD allowance as a fraction of tol
leaf, eta, dsvd, rank0, ext              LEAF, ETA, DIRECT_SVD_ENTRIES (log2), first rank guess per density,
                                         EXTENDED_CLUSTER_LIMIT
cut      32 (auto: -ln(.01 tol))         attenuation exponent of dropped lossy interior routes
pair     1                               0: assemble the two polarizations one after the other
single   0                               1: complex64 near/far/sample payload; 2: and a complex64 inverse
trace    file                            per-phase peak RSS (resets VmHWM, so peak_mib of the harness is void)
"""
import inspect
import json
import math
import re
import sys
import textwrap


_SOURCES = {}


def _rewrite(owner, name, pairs, namespace):
    """Replace literal source fragments of a function or method, in place."""
    key = id(owner), name
    source = _SOURCES.get(key) or textwrap.dedent(inspect.getsource(getattr(owner, name)))
    for old, new in pairs:
        if source.count(old) < 1:
            raise RuntimeError('{}: fragment not found: {}'.format(name, old))
        source = source.replace(old, new)
    _SOURCES[key] = source
    scope = {}
    exec(compile(source, '<loosen:{}>'.format(name), 'exec'), namespace, scope)
    setattr(owner, name, scope[name])


class _Self:
    def __init__(self, values):
        self.__dict__.update(values)


def install(a):
    p = dict(a.param)
    base = _status()
    if p.get('tol', 'prod') != 'prod':
        _relax(a, p)
    if 'trace' in p:
        _trace(p['trace'], base)


def _relax(a, p):
    get = lambda name, default: float(p[name]) if name in p else default
    tol = float(p['tol'])
    gate = get('gate', 10*tol)
    limit = get('solve', tol)
    refine = get('refine', 3e-15 if tol <= 1e-12 else .01*tol)
    pre = get('pre', max(1e-8, 10*tol))
    upgrade = get('upgrade', 1e-10 if tol <= 1e-12 else pre)
    rebuild = 2e-10 if tol <= 1e-12 else pre/50
    rhs = get('rhs', max(2e-15, .01*tol) if tol > 1e-12 else 2e-15)
    floor = get('floor', max(1e-14, .01*tol))
    derived = dict(tol=tol, gate=gate, solve=limit, refine=refine, pre=pre, upgrade=upgrade, rhs=rhs, floor=floor)
    a.param['derived'] = json.dumps(derived)

    import ghost_backend.compressed.hmatrix as h
    import ghost_backend.compressed.hmatrix_factor as hf
    import ghost_backend.compressed.factor as f
    import ghost_backend.linalg.sweep as sweep
    import ghost_backend.twod.constants as constants
    import ghost_backend.twod.solver as solver

    # Operator.
    h.TOLERANCE, h.OPERATOR_ERROR_LIMIT = tol, gate
    if 'leaf' in p:
        h.LEAF = int(p['leaf'])
    if 'eta' in p:
        h.ETA = float(p['eta'])
        h.HMatrixOperator.__init__.__defaults__ = tuple(
            h.ETA if value == 2.25 else value for value in h.HMatrixOperator.__init__.__defaults__)
        h.forecast_storage.__defaults__ = (None, h.ETA)
    if 'ext' in p:
        h.EXTENDED_CLUSTER_LIMIT = int(p['ext'])
    if 'dsvd' in p:
        h.DIRECT_SVD_ENTRIES, h.DIRECT_SVD_WIDTH = 1 << int(p['dsvd']), 1 << (int(p['dsvd'])//2)
    _rewrite(h, '_leading_columns', [('1e-14*scale', '{!r}*scale'.format(floor))], h.__dict__)
    _rewrite(h, '_solve', [('cond=1e-14', 'cond={!r}'.format(floor))], h.__dict__)
    srows = p.get('srows', 'prod' if tol <= 1e-12 else '64')
    if srows != 'prod':
        _rewrite(h, '_sample', [('SAMPLE_BYTES // (16*n)', 'min({}, SAMPLE_BYTES // (16*n))'.format(int(srows)))], h.__dict__)
    if 'svd' in p:
        h._truncation_fraction = lambda targets: float(p['svd'])
    if 'rank0' in p:
        _rewrite(h, '_assemble', [('int(16*first.density)', 'int({}*first.density)'.format(float(p['rank0'])))], h.__dict__)

    # Solve gates. HMatrixFactor.inverse binds its default when it is defined.
    f.SOLVE_BACKWARD_ERROR_LIMIT = hf.SOLVE_BACKWARD_ERROR_LIMIT = limit
    constants.DENSE_LINEAR_BACKWARD_ERROR_MAX = solver.DENSE_LINEAR_BACKWARD_ERROR_MAX = limit
    probe = max(f.CONDITION_PROBE_BACKWARD_ERROR_LIMIT, limit)
    f.CONDITION_PROBE_BACKWARD_ERROR_LIMIT = hf.CONDITION_PROBE_BACKWARD_ERROR_LIMIT = probe
    checked = hf.HMatrixFactor.inverse
    def inverse(self, rhs, trans=0, return_residual=False, limit=limit):
        return checked(self, rhs, trans, return_residual, limit)
    hf.HMatrixFactor.inverse = inverse
    f.REFINEMENT_BACKWARD_ERROR = refine

    # Inverse. The coarse rebuild and the small-block QR carry inline limits.
    f.PRECONDITIONER_TOLERANCE, f.UPGRADED_PRECONDITIONER_TOLERANCE = pre, upgrade
    f.COMPACT_PRECONDITIONER_TOLERANCE = max(1e-6, 10*pre)
    fresh = f.CompressedFactor._fresh_build
    if tol > 1e-12 or 'pre' in p:
        def fresh_build(self, *, allow_upgrade=True):
            self.initial_preconditioner_tolerance = pre
            return fresh(self, allow_upgrade=allow_upgrade)
        source = textwrap.dedent(inspect.getsource(fresh)).replace('2e-10', repr(rebuild))
        scope = {}; exec(compile(source, '<loosen:_fresh_build>', 'exec'), f.__dict__, scope); fresh = scope['_fresh_build']
        f.CompressedFactor._fresh_build = fresh_build
        _rewrite(f.CompressedFactor, 'inverse', [('2e-10', repr(rebuild))], f.__dict__)
        _rewrite(hf.HMatrixSystem, 'compress_block', [('self.tolerance < 1.e-6', 'self.tolerance < 1.')], hf.__dict__)

    # Right-hand-side basis.
    if rhs > 2e-15:
        _rewrite(sweep, 'solve', [('2e-15*norm', '{!r}*norm'.format(rhs)), ('error > 1e-14', 'error > {!r}'.format(5*rhs))],
                 sweep.__dict__)
    if 'cut' in p:
        # Attenuation exponent beyond which a lossy interior route is dropped with a rigorous bound.
        import ghost_backend.compressed.runtime as runtime
        value = -math.log(.01*tol) if p['cut'] == 'auto' else float(p['cut'])
        _rewrite(runtime, '_regional', [('cut=32', 'cut={!r}'.format(value))], runtime.__dict__)
    if p.get('pair') == '0':
        # Assemble the polarizations one after the other: never two operators in memory.
        import ghost_backend.compressed.runtime as runtime
        _rewrite(runtime, 'hierarchical', [("    if sources:\n        from ghost_backend.execution.memory_budget import current",
            "    if sources:\n        return None, 'separate polarizations requested'\n        from ghost_backend.execution.memory_budget import current")],
            runtime.__dict__)
    if int(p.get('single', 0)):
        import importlib.util, os
        sys.modules['loosen_plug'] = sys.modules.get('loosen_plug') or _Self(globals())
        spec = importlib.util.spec_from_file_location('loosen_single', os.path.join(os.path.dirname(__file__), 'single.py'))
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        module.install(int(p['single']))


# ---- per-phase peak memory ---------------------------------------------------
def _status():
    with open('/proc/self/status') as stream:
        text = stream.read()
    return {key: int(re.search(key + r':\s+(\d+)', text).group(1))/1024 for key in ('VmHWM', 'VmRSS', 'RssAnon', 'RssFile')}


def _reset():
    with open('/proc/self/clear_refs', 'w') as stream:
        stream.write('5')


class _Phases:
    def __init__(self, path):
        import time
        self.path, self.rows, self.stack, self.clock = path, [], ['other'], time.perf_counter
        self.t = self.clock(); self.cpu_clock = time.process_time; self.c = self.cpu_clock()

    def mark(self, action):
        s = _status(); now = self.clock(); used = self.cpu_clock()
        self.rows.append(dict(phase='/'.join(self.stack), action=action, seconds=now-self.t, cpu=used-self.c, peak=s['VmHWM'],
                              rss=s['VmRSS'], anon=s['RssAnon'], file=s['RssFile']))
        _reset(); self.t, self.c = now, used

    def wrap(self, owner, name, label):
        original = getattr(owner, name)
        def wrapped(*args, **kwargs):
            self.mark('enter ' + label); self.stack.append(label)
            try:
                return original(*args, **kwargs)
            finally:
                self.mark('leave ' + label); self.stack.pop()
        wrapped.__wrapped__ = original
        setattr(owner, name, wrapped)

    def dump(self):
        self.mark('exit')
        with open(self.path, 'w') as stream:
            json.dump(self.rows, stream, indent=0)


def _trace(path, base):
    import atexit
    import ghost_backend.twod.solver  # the imports of any solve
    import ghost_backend.compressed.hmatrix as h
    import ghost_backend.compressed.hmatrix_factor as hf
    import ghost_backend.linalg.sweep as sweep
    phases = _Phases(path)
    phases.rows.append(dict(phase='numpy', action='start', seconds=0., cpu=0., peak=base['VmHWM'], rss=base['VmRSS'],
                            anon=base['RssAnon'], file=base['RssFile']))
    phases.mark('imports')
    phases.wrap(h, '_sample', 'sample')
    phases.wrap(h.HMatrixOperator, '_norms', 'norms')
    phases.wrap(h.HMatrixOperator, '_validate', 'validate')
    phases.wrap(h, '_assemble', 'assemble')
    phases.wrap(hf.HMatrixFactor, '_build', 'inverse')
    phases.wrap(sweep, 'solve', 'sweep')
    atexit.register(phases.dump)
