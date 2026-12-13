"""Driver: solve a geometry text with a chosen GHOST tree in a fresh process.
As a module: run(root, text, freq, angles, obs=None, **kw) -> dict(VV=, HH=, meta=)
As a script: gh.py SPEC.json  (internal)
"""
import json, os, subprocess, sys, tempfile, time, resource
import numpy as np
HERE = os.path.abspath(__file__)

def run(root, text, freq, angles, obs=None, backend='dense', degree=1, units='meters', strategy='global',
        strict=False, threads=1, env=None, cond=True, timeout=7000, extra=None):
    d = tempfile.mkdtemp(prefix='gh_', dir=os.environ.get('GH_TMP'))
    spec = dict(root=root, text=text, freq=freq if isinstance(freq, (list, tuple)) else [freq], angles=list(map(float, angles)),
                obs=None if obs is None else list(map(float, obs)), backend=backend, degree=degree, units=units,
                strategy=strategy, strict=strict, threads=threads, cond=cond, out=d + '/o.npz', extra=extra or {})
    open(d + '/spec.json', 'w').write(json.dumps(spec))
    e = dict(os.environ); e.update(env or {}); e.setdefault('GHOST_2D_MIRROR_LU', '0')
    p = subprocess.run([sys.executable, HERE, d + '/spec.json'], capture_output=True, text=True, env=e, timeout=timeout)
    rep = json.loads(open(d + '/rep.json').read()) if os.path.exists(d + '/rep.json') else dict(error='crash: ' + p.stderr[-800:])
    rep['stderr'] = p.stderr[-2000:]
    if os.path.exists(spec['out']):
        z = np.load(spec['out']); rep['VV'] = z['VV']; rep['HH'] = z['HH']
    return rep

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])); sys.path.insert(0, spec['root'])
    import warnings; caught = []
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod import solver
    opts = dict(factorization=spec['backend'], basis_order=spec['degree'], mesh_strategy=spec['strategy'],
                assembly_threads=spec['threads'], blas_threads=spec['threads'])
    opts.update(spec['extra'].get('options', {}))
    t0 = time.perf_counter(); err = None; result = None
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            with execution_scope(opts, limit_blas=True):
                snap = build_geometry_snapshot(*parse_geometry(spec['text']))
                kw = dict(geometry_units=spec['units'], compute_condition_number=spec['cond'], strict_quality_gate=spec['strict'])
                kw.update(spec['extra'].get('solve', {}))
                if spec['obs'] is not None:
                    result = solver.solve_bistatic_rcs_2d(snap, spec['freq'], spec['angles'], spec['obs'], **kw)
                else:
                    result = solver.solve_monostatic_rcs_2d(snap, spec['freq'], spec['angles'], **kw)
            caught = [str(x.message)[:300] for x in w]
    except Exception as exc:
        err = '{}: {}'.format(type(exc).__name__, str(exc)[:600])
    rep = dict(seconds=time.perf_counter() - t0, error=err, warnings=caught,
               peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    if result is not None:
        m = result['metadata']
        A = {p: np.asarray([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]]) for p in ('VV', 'HH')}
        nf = len(spec['freq'])
        for p in A: A[p] = A[p].reshape(nf, -1)
        np.savez(spec['out'], **A)
        for k in ('dense_largest_system', 'linear_backend', 'quality_gate', 'condition_est_max', 'residual_norm_max', 'panel_count', 'linear_node_count'):
            rep[k] = m.get(k)
        rep['stages'] = (m.get('runtime_profile') or {}).get('stage_seconds')
        rep['meta_keys'] = sorted(m.keys())
        if spec['extra'].get('dump_meta'):
            rep['meta'] = json.loads(json.dumps(m, default=str))
    open(os.path.dirname(sys.argv[1]) + '/rep.json', 'w').write(json.dumps(rep, default=str))
