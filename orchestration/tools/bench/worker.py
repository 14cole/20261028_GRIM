"""Private fresh-process worker. Invoked only in a newly exported, pinned source tree."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

if __name__ == '__main__' and sys.stdin.buffer.read(1) != b'1':
    raise SystemExit('parent did not admit worker')

if __name__ in ('__main__', 'worker'):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import numpy as np
    from catalog import digest, encode, file_hash, require
    ROOT = Path.cwd().resolve()  # Windows temporary folders can use an 8.3 alias
    JOB = json.loads((ROOT.parent / 'job.json').read_bytes())
    REFERENCE = JOB['reference']
    CAPTURE = ROOT.parent / 'batches'
    sys.path.insert(0, str(ROOT))
    from ghost_backend.execution.options import (automatic_options, execution_scope,
                                                 fresh_cpu_budget, blas_core_budget)
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg import sweep
    from ghost_backend.twod import solver
    from ghost_backend.twod.assembly.native import far, library_path
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from scripts.benchmark_twod_asymmetric import geometry


def install_audit():
    """Only untimed passes copy solutions and re-contract them with fresh dense rows."""
    channel = solver.solve_monostatic_rcs_2d_single_polarization
    solve = sweep.solve
    coupled = solver._build_linear_coupled_infos
    active = {}

    def trace(mesh, *a, **kw):
        if active:
            h = hashlib.sha256()
            h.update(np.asarray([n.xy for n in mesh.nodes], dtype='<f8').tobytes())
            h.update(np.asarray([(e.seg_type, e.ibc_flag, e.pos_mat, e.neg_mat, *e.node_ids)
                                 for e in mesh.elements], dtype='<i8').tobytes())
            active['mesh'] = h.hexdigest()
        return coupled(mesh, *a, **kw)

    def observe(**kw):
        idx = JOB['frequencies'].index(kw['frequencies_ghz'][0])
        key = str(idx) + '-' + kw['polarization']
        active.update(key=key, offset=0, mesh=None, checks=[])
        try:
            r = channel(**kw)
            require(active['offset'] == 361 and active['mesh'], 'missing audit columns or mesh')
            path = CAPTURE / (key+'.json')
            if REFERENCE:
                require(json.loads(path.read_bytes()) == active['mesh'], 'actual mesh mismatch')
                (CAPTURE / (key+'.check')).write_bytes(encode(active['checks']))
            else:
                path.write_bytes(encode(active['mesh']))
            return r
        finally:
            active.clear()

    def track(factor, rhs, *args, **kwargs):
        start = active['offset']
        key = active['key']
        active['offset'] += rhs.shape[1]
        if not REFERENCE:
            x = solve(factor, rhs, *args, **kwargs)
            np.save(CAPTURE / f'{key}-{start}-b.npy', rhs, allow_pickle=False)
            np.save(CAPTURE / f'{key}-{start}-x.npy', x, allow_pickle=False)
            return x
        # Allow a different admitted batch size in the reference.
        offset = 0
        while offset < rhs.shape[1]:
            pos = start+offset
            sizes = [int(p.name.split('-')[-2]) for p in CAPTURE.glob(key+'-*-b.npy')]
            base = max(n for n in sizes if n <= pos)
            def read(part):
                path = CAPTURE / f'{key}-{base}-{part}.npy'
                return np.load(path, mmap_mode='r', allow_pickle=False)[:, pos-base:]
            b, x = read('b'), read('x')
            n = min(rhs.shape[1]-offset, b.shape[1])
            require(n > 0 and b.shape == x.shape and rhs.shape[0] == len(b), 'batch gap')
            b, x = b[:, :n], x[:, :n]
            r = rhs[:, offset:offset+n]
            np.testing.assert_allclose(b, r, atol=0, rtol=1e-13, equal_nan=False)
            physical, scaled = factor.backward_errors_by_column(x, r, r - factor.a @ x)
            active['checks'].append(dict(channel=key, first=pos, columns=n,
                                         physical=float(physical.max()), equilibrated=float(scaled.max())))
            offset += n
        return solve(factor, rhs, *args, **kwargs)

    solver._build_linear_coupled_infos = trace
    solver.solve_monostatic_rcs_2d_single_polarization = observe
    sweep.solve = track


def execute():
    path = Path(library_path('far')).resolve()
    filename = 'NATIVE_LIBRARIES' + ('' if os.name == 'nt' else '_LINUX') + '.json'
    manifest = json.loads((ROOT / filename).read_bytes())
    match = next(x for x in manifest['libraries'] if (ROOT / x['path']).resolve() == path)
    require(path.is_relative_to(ROOT), 'native library outside export')
    require(match['sha256'] == file_hash(path), 'native hash mismatch')
    require(far.library() is not None, 'native library failed to load')
    if JOB['name'] == 'airfoil':
        scene, directory = load_geometry_snapshot(str(ROOT/'ghost_backend'/'airfoil.geo'), {})
        units = 'inches'
    else:
        scene, directory, _, units = geometry(JOB['name'])
    if JOB['size'] is not None:
        for seg in scene['segments']:
            seg['properties'][1] = str(JOB['size'])
    angles = list(range(361))
    fs = JOB['frequencies']
    request = dict(geometry_snapshot=scene, material_base_dir=directory, geometry_units=units,
                   frequencies_ghz=fs, elevations_deg=angles, compute_condition_number=True,
                   strict_quality_gate=True)
    budget = JOB['ref_cap'] if REFERENCE else JOB['cap']
    threads = 1 if REFERENCE else JOB['threads']
    opts = dict(automatic_options(budget), mesh_strategy=JOB['mesh'],
                assembly_threads=threads, blas_threads=threads, factorization=JOB['backend'])
    if REFERENCE:
        opts.update(factorization='dense', rhs_compression='off')
    rows = {}

    def complete(f, result):
        m = result['metadata']
        require(f not in rows and m['quality_gate']['passed'], 'duplicate or rejected unit')
        if REFERENCE:
            require(m['linear_backend'] == 'cpu', 'reference not dense')
        rows[f] = dict(n=m['dense_largest_system'], mesh=m['mesh_strategy_used'],
                       backend=m['linear_backend'], condition=m.get('condition_est_max'),
                       residual=m.get('residual_norm_max'), grant=m.get('frequency_worker'),
                       retries=len(m.get('failed_attempts') or []))

    with compact_samples(), execution_scope(opts, limit_blas=True,
                                           assembly_threads=None if threads == 'auto' else threads):
        cpus = [fresh_cpu_budget(), blas_core_budget()]
        start = time.perf_counter()
        result = run_fresh(solver.solve_monostatic_rcs_2d, request, opts, 'double', False,
                           frequency_workers=1 if REFERENCE else JOB['workers'],
                           on_frequency_complete=complete)
        seconds = time.perf_counter() - start
    samples = result['samples']
    expected = [(f, a, p) for f in fs for a in angles for p in ('VV','HH')]
    require(set(rows) == set(fs) and [(s['frequency_ghz'], s['theta_inc_deg'], s['polarization'])
                                    for s in samples] == expected, 'incomplete coverage')
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples], dtype='<c16')
    require(np.isfinite(fields).all(), 'nonfinite result')
    fields.tofile(ROOT.parent/'fields.bin')
    m = result['metadata']
    plan = m['frequency_execution']
    require(plan.get('peak_reserved_gib', 0) <= budget+1e-9, 'reservation above budget')
    keys = ('mode', 'workers', 'maximum_active_workers', 'cpu_budget', 'memory_budget_gib',
            'peak_reserved_gib', 'peak_reserved_scratch_bytes', 'units_deferred_for_scratch',
            'units_lost_to_worker_failure', 'units_deferred_for_memory')
    record = dict(seconds=seconds, cpus=cpus, native=match['sha256'],
                  geometry=digest(encode({k:v for k,v in scene.items() if k != 'source_path'})), units=[rows[f] for f in fs],
                  plan={k:plan[k] for k in keys if k in plan},
                  stages=m['runtime_profile']['stage_seconds'])
    (ROOT.parent/'worker.json').write_bytes(encode(record))


def audit_initializer(stop, progress):
    # GHOST suppresses __main__ on spawn. Capture inside real workers too.
    from ghost_backend.execution import frequency_sweep
    frequency_sweep._initialize(stop, progress)
    install_audit()


if __name__ == '__main__':
    if not JOB['pair']:
        from ghost_backend.execution import frequency_sweep
        from worker import audit_initializer as init
        frequency_sweep._initialize = init
        install_audit()
    execute()
