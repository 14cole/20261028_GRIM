"""Cross-platform solver-worker exercise. Run stock and candidate in fresh processes."""
import argparse
import json
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil
import scipy


def sample_memory(stop, peaks):
    parent = psutil.Process()
    while not stop.is_set():
        total = private = 0
        for proc in [parent, *parent.children(recursive=True)]:
            try:
                info = proc.memory_info()
                total += info.rss
                private += getattr(info, 'private', 0)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        peaks['rss'] = max(peaks['rss'], total)
        peaks['private'] = max(peaks['private'], private)
        stop.wait(.10)


def one_job(root, fixture, out, budget, frequencies=None, workers='auto'):
    sys.path.insert(0, str(root / 'tools/GHOST'))
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod import solver
    from ghost_backend.twod.samples import compact_samples

    certified = fixture == 'airfoil'
    src = root / 'airfoil.geo' if certified else Path(__file__).with_name('seven.geo')
    freqs = frequencies or ([2., 3., 5.] if certified else [2.4, 3.4, 4.4])
    args = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(src.read_text())),
                geometry_units='inches' if certified else 'meters',
                frequencies_ghz=freqs, elevations_deg=list(range(0, 360, 2)))
    options = dict(opt.EFFICIENT_DEFAULTS, ram_budget_gib=budget)
    if not certified:
        options.update(mesh_strategy='global', basis_order=1, mesh_grading=False)
    options = opt.validate_options(options)
    solve = (solver.solve_monostatic_rcs_2d_certified if certified else solver.solve_monostatic_rcs_2d_survey)
    out.mkdir(parents=True, exist_ok=True)
    record = dict(frequencies_ghz=freqs,budget_gib=budget,os=platform.platform(),logical_cpu_count=psutil.cpu_count(),
                  physical_cpu_count=psutil.cpu_count(logical=False),physical_memory=psutil.virtual_memory().total,
                  python=sys.version,numpy=np.__version__,scipy=scipy.__version__,requested_cores=2,requested_workers=workers)
    try:
        record['commit'] = subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    except subprocess.CalledProcessError:
        record['commit'] = None
    started = time.perf_counter()
    stop, peaks = threading.Event(), dict(rss=0, private=0)
    monitor = threading.Thread(target=sample_memory,args=(stop,peaks),daemon=True)
    completed = []
    monitor.start()
    try:
        workers = workers if workers=='auto' else int(workers)
        with opt.cpu_allocation_scope(2), opt.execution_scope(options, limit_blas=True), linear_precision('double'), compact_samples():
            recovery = RecoveryRun.create(out/'runs',args,options,'double',certified)
            def published(freq, result):
                completed.append(dict(frequency=freq, seconds=time.perf_counter()-started, in_worker=result is None))
            result = run_fresh(solve,args,options,'double',certified,frequency_workers=workers,
                               recovery=recovery,on_frequency_complete=published)
        record['seconds'] = time.perf_counter()-started
        record['completed'] = completed
        record['execution'] = result['metadata']['frequency_execution']
        meta_rows = []
        for path in sorted((recovery.directory/'frequencies').glob('*.npz')):
            with np.load(path) as raw:
                header=json.loads(raw['header'].tobytes())
            meta = header['result']['metadata']
            profile = meta['runtime_profile']
            meta_rows.append(dict(frequency=header['frequency'], panels=meta.get('panel_count'),
                gate=meta['quality_gate']['passed'],certified=meta.get('mesh_convergence_certified'),
                operators=profile['stage_calls'].get('operators'), stage_seconds=profile['stage_seconds'],
                degree=meta.get('polynomial_degree'), worker=meta.get('frequency_worker'),
                steps=[dict(mode=r.get('backend'), degree=r.get('polynomial_degree'), panels=r.get('panels'))
                       for r in meta.get('adaptive_mesh',{}).get('steps',[])]))
        record['units']=meta_rows
        fields={}
        for source in ('VV','HH'):
            rows=result['co_solved_samples'][source]
            for f in freqs:
                items=[row for row in rows if float(row['frequency_ghz'])==f]
                values=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in items])
                assert values.shape==(180,) and np.isfinite(values).all()
                fields[f'{source}_{f:g}']=values
        np.savez(out/'fields.npz', **fields)
        assert len(completed)==len(freqs)==len(meta_rows)
        assert all(r['gate'] and (r['certified'] or not certified) for r in meta_rows)
        assert sorted(row['frequency'] for row in meta_rows)==sorted(freqs)
        record['outcome']='published'
    finally:
        stop.set()
        monitor.join()
        record['peak_tree_rss_gib']=peaks['rss']/2**30
        record['peak_tree_private_gib']=peaks['private']/2**30 or None
        (out/'record.json').write_text(json.dumps(record,indent=2,default=str))
    print(json.dumps({k:v for k,v in record.items() if k not in ('execution','units')}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('fixture',choices=('seven','airfoil'))
    p.add_argument('out',type=Path)
    p.add_argument('budget',type=float)
    p.add_argument('--freqs',type=str)
    p.add_argument('--workers',default='auto')
    a=p.parse_args()
    one_job(a.root.resolve(),a.fixture,a.out,a.budget,
            [float(x) for x in a.freqs.split(',')] if a.freqs else None,workers=a.workers)
