"""One isolated, fixed-input Linux measurement. No board or network reads."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path
import numpy as np
from shapes import FREQ, geometry


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def install_probe(which, folder, checks, calls):
    """Untimed only. Compare each delivered batch against a separate dense run."""
    from ghost_backend.linalg import sweep
    from ghost_backend.twod.assembly.native import near
    from ghost_backend.twod import solver
    solve, coupled = sweep.solve, solver._build_linear_coupled_infos
    state = dict(batch=0, meshes=[])

    def mesh(mesh, *args, **kw):
        h = hashlib.sha256(np.asarray([x.xy for x in mesh.nodes], dtype='<f8').tobytes())
        h.update(np.asarray([(e.seg_type, e.ibc_flag, e.pos_mat, e.neg_mat, *e.node_ids)
                             for e in mesh.elements], dtype='<i8').tobytes())
        state['meshes'].append(h.hexdigest())
        return coupled(mesh, *args, **kw)

    def count(fn, label):
        def wrapped(*a, **kw):
            result = fn(*a, **kw)
            if result is not None:
                calls[label] = calls.get(label, 0)+1
            return result
        return wrapped

    def trace(factor, rhs, *a, **kw):
        batch = state['batch']
        state['batch'] += 1
        x = solve(factor, rhs, *a, **kw)
        shape = list(rhs.shape)
        require(np.isfinite(x).all() and np.isfinite(rhs).all(), 'nonfinite batch')
        row = dict(shape=shape, x=sha(x.tobytes()), b=sha(rhs.tobytes()))
        if which == 'ref':
            for arm in ('base', 'trial'):
                captured = np.load(folder/f'{arm}-{batch}.npy', allow_pickle=False)
                require(captured.shape == rhs.shape, 'solution shape mismatch')
                p, e = factor.backward_errors_by_column(captured, rhs, rhs - factor.a @ captured)
                row[arm] = [float(p.max()), float(e.max()), int((p > 1e-12).sum()), int((e > 1e-12).sum())]
        else:
            with (folder/f'{which}-{batch}.npy').open('xb') as file:
                np.save(file, x, allow_pickle=False)
        checks.append(row)
        return x

    if which == 'trial':
        for attr in ('p1_fixed', 'p1_touching'):
            setattr(near, attr, count(getattr(near, attr), attr))
    solver._build_linear_coupled_infos = mesh
    sweep.solve = trace
    return state


def measure(root, key, arm, mode, folder):
    sys.path.insert(0, str(root))
    from ghost_backend.execution.options import execution_scope, automatic_options
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    from ghost_backend.twod.samples import compact_samples
    scene, directory, units = geometry(root, key)
    scene_hash = sha(json.dumps({k: v for k, v in scene.items() if k != 'source_path'},
                                sort_keys=True, allow_nan=False).encode())
    checks, calls = [], {}
    opt = dict(automatic_options(5.), assembly_threads=1, blas_threads=1, basis_order=1,
               mesh_strategy='global', angle_batch_size=256)
    if mode == 'audit':
        state = install_probe(arm, folder, checks, calls)
        if arm == 'ref':
            opt.update(factorization='dense', rhs_compression='off', dense_residual_storage='memory')
    start = time.perf_counter()
    with execution_scope(opt, limit_blas=True), compact_samples():
        result = solve_monostatic_rcs_2d(scene, [FREQ[key]], list(range(361)),
            material_base_dir=directory, geometry_units=units, strict_quality_gate=True,
            compute_condition_number=True)
    seconds = time.perf_counter()-start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    meta = result['metadata']
    samples = result['samples']
    require([(s['frequency_ghz'], s['theta_inc_deg'], s['polarization']) for s in samples] ==
            [(FREQ[key], i, p) for i in range(361) for p in ('VV', 'HH')], 'coverage')
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples],
                      dtype='<c16').reshape(361, 2)
    require(np.isfinite(fields).all(), 'nonfinite field')
    payload = dict(case=key, arm=arm, GHz=FREQ[key], scene=scene_hash, wall=seconds, peak=peak,
                   stages=meta['runtime_profile']['stage_seconds'], backend=meta['linear_backend'],
                   n=meta['dense_largest_system'], cond=meta['condition_est_max'],
                   passed=bool(meta['quality_gate']['passed']), digest=sha(fields.tobytes()))
    if mode == 'audit':
        payload.update(batches=checks, calls=calls, meshes=state['meshes'])
        with (folder/(arm+'.npy')).open('xb') as f:
            np.save(f, fields, allow_pickle=False)
    return payload


if __name__ == '__main__':
    root, key, arm, mode, folder = sys.argv[1:]
    print(json.dumps(measure(Path(root), key, arm, mode, Path(folder)), allow_nan=False))
