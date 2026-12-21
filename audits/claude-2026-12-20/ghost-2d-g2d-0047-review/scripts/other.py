"""Bistatic, BoR and recovery controls through the shared pool routine.

other.py EXPORT STYLE(bi|bor|recovery) LISTENER(on|off)
"""
import sys, os, json, hashlib, tempfile, time
G, STYLE, LISTEN = sys.argv[1:4]
sys.path.insert(0, G); sys.path.insert(0, os.path.join(G, 'scripts'))
import numpy as np
from pathlib import Path
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.twod import solver
from benchmark_twod_asymmetric import geometry


def main():
    opts = dict(automatic_options(4.), mesh_strategy='global', basis_order=1, assembly_threads=1, blas_threads=1)
    freqs = [.70, 1.00, 1.25, 1.45]
    budget = 4.
    if STYLE == 'bor':
        from ghost_backend.runs.inputs import load_geometry_snapshot
        from ghost_backend.bor import dispatch, options
        geo, folder = load_geometry_snapshot(str(Path(G)/'ghost_backend/geometry/geometries/BOR/pec_cylinder_r4_h10_in.geo'), {})
        solve = dispatch.solve_monostatic_rcs_bor
        args = dict(geometry_units='inches', elevations_deg=[10., 35., 60., 85.], workers=1, n_modes=16)
        opts = options.validate_options({})
        freqs = [.08, .10, .12]
        budget = 8.
    else:
        geo, folder, _, units = geometry('rotated80')
        for seg in geo['segments']:
            seg['properties'][1] = '94'
        args = dict(geometry_units=units, compute_condition_number=True, strict_quality_gate=True)
        if STYLE == 'bi':
            opts.update(factorization='dense')
            args.update(incidence_angles_deg=[13., 89., 201.], observation_angles_deg=list(range(0, 360, 3)))
            solve = solver.solve_bistatic_rcs_2d
        else:
            args['elevations_deg'] = list(range(361))
            solve = solver.solve_monostatic_rcs_2d
    args.update(geometry_snapshot=geo, material_base_dir=folder, frequencies_ghz=freqs)
    seen, done = [], []
    if LISTEN == 'on':
        args['progress_callback'] = lambda d, t, m: seen.append((int(d), int(t)))
    closes = []
    close = fs._close

    def timed(*a):
        tic = time.monotonic()
        try:
            return close(*a)
        finally:
            closes.append(time.monotonic()-tic)
    fs._close = timed
    with tempfile.TemporaryDirectory() as d:
        rec = RecoveryRun.create(d, args, opts, 'double', False) if STYLE == 'recovery' else None
        data = fs.compute_parallel(solve, rec.arguments(args) if rec else args, None, None, opts, 'double', False, 2, budget,
                                   recovery_directory=rec.directory if rec else None,
                                   on_frequency_complete=lambda f, r: done.append((f, r is None)))
        raw, counts = [], []
        for f in data['completed']:
            rows = (rec.load(f) if rec else data['unsaved'][f])['samples']
            counts.append(len(rows))
            raw.extend(complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows)
    time.sleep(.3)
    print(json.dumps(dict(pin=os.path.basename(G), style=STYLE, listen=LISTEN, completed=data['completed'], pending=data['pending'],
        counts=counts, finite=bool(np.isfinite(raw).all()), digest=hashlib.sha256(np.array(raw, '<c16').tobytes()).hexdigest()[:16],
        active=data['details']['maximum_active_workers'], lost=data['details']['units_lost_to_worker_failure'],
        events=len(seen), last=seen[-1] if seen else None,
        back=sum(b[0] < a[0] for a, b in zip(seen, seen[1:])), over=sum(d > t for d, t in seen),
        early=sum(d >= t for d, t in seen[:-1]), parent_only_results=[x[1] for x in done],
        close=round(closes[0], 3), children=len(fs.mp.active_children()))), flush=True)


if __name__ == '__main__':
    main()
