"""Forecast real desktop sweeps under named CPU and solver GiB budgets. Does not start solves."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import time
from unittest.mock import patch

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('repo', type=Path)
parser.add_argument('out', type=Path)
parser.add_argument('--angles', type=int, nargs='+', default=[181, 361])
parser.add_argument('--budgets', type=float, nargs='+', default=[4, 6, 8, 12, 16, 24])
parser.add_argument('--cores', type=int, nargs='+', default=[2, 4, 8])
args = parser.parse_args()
root = args.repo.resolve()
sys.path.insert(0, str(root / 'tools/GHOST'))
from ghost_backend.ui.solver import SolverTab, _SolveWorker
from ghost_backend.runs.setup import two_d_request, DEFAULT_QUALITY, check_run_setup
from ghost_backend.execution import options, frequency_sweep
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope

geometry = root / 'airfoil.geo'
snapshot, source, base, digest = SolverTab._load_geometry_file_for_solver(str(geometry))
frequencies = [float(n) for n in range(1, 11)]
metadata = dict(geometry=geometry.name, sha256=digest, checkout=subprocess.check_output(
    ['git','-C', str(root),'rev-parse','HEAD'],text=True).strip(),
    frequency_sweep_py_sha256=hashlib.sha256(Path(frequency_sweep.__file__).read_bytes()).hexdigest(),
    method='Shipping/study branch compute_parallel automatic with real geometry selector, stopped at ProcessPoolExecutor construction. CPU and available memory probes fixed for simulation; budget_gib is the total solver allocation after OS headroom. GUI check_run_setup preflight primes scope before planning. Same ten-frequency mesh scope as fresh_sweep.run_fresh; each checked frequency has its own selector call. First admitted set mirrors cost order and reservation fitting. Maximum packable assumes arbitrary completion order. No numerical solve, runtime overlap or RSS is measured by this script.',
    frequencies_ghz=frequencies, units='inches', mesh='Automatic', comparison='Standard', polarizations=['TE','TM'], scenarios=[])
class StopBeforeWorkers(Exception):
    pass

def forecast_setup(n):
    angle_start = {181:-90, 361:0}[n]
    angles = [float(i) for i in range(angle_start, angle_start+n)]
    gui = two_d_request(frequencies, angles, 'inches', True, 'standard','monostatic',[])
    worker = _SolveWorker(snapshot, source, base, frequencies, angles, 'inches', DEFAULT_QUALITY,
        mesh_certification=gui['mesh_certification'], accuracy_target=gui['accuracy'],
        solver_method=gui['solver_method'], lu_precision=gui['lu_precision'],
        execution_options=gui['execution_options'], preflight_setup=gui)
    with options.execution_scope(worker.execution_options):
        return worker, worker._monostatic_2d_arguments(snapshot, None)

def model(worker, request, n, cores, budget):
    plans = []
    source_plan = frequency_sweep._plan
    def capture(arguments, opts, certified, frequencies, workers, numerical_budget, cores):
        recs = source_plan(arguments, opts, certified, frequencies, workers, numerical_budget, cores)
        def reduce(r):
            chosen = r['selection']
            mesh = [dict(frequency=m.get('frequency_ghz'),pol=m.get('polarization'),phase=m['phase'],panels=m['panels'],unknowns=m.get('unknowns'),nodes=m['resources'].get('nodes'),degree=m.get('polynomial_degree')) for m in chosen['meshes']]
            return dict(frequency=r['frequency'],cpus=r['cpus'],memory_gib=r['memory_gib'],cost=r['cost'],backend=chosen['selected'],
                forecast_reused=bool(chosen.get('forecast_reused')), angle_batch_size=r['angle_batch_size'],
                mesh=mesh,candidates={mode:{'cost':values['cost'],'peak_gib':values['peak_gb']} for mode,values in chosen['candidates'].items()})
        plans.append(dict(width=workers,numerical_budget_gib=numerical_budget,records=[reduce(r) for r in recs]))
        return recs
    width = 1
    def stop(**kwargs):
        nonlocal width
        width = kwargs['max_workers']
        raise StopBeforeWorkers()
    with ExitStack() as ctx:
        ctx.enter_context(patch.object(options,'physical_core_count',return_value=cores))
        ctx.enter_context(patch.object(options,'_usable_logical_cpus',return_value=cores))
        if hasattr(frequency_sweep, '_quota_cpu_budget'):
            ctx.enter_context(patch.object(frequency_sweep,'_quota_cpu_budget',side_effect=lambda value: min(value, cores)))
        ctx.enter_context(patch.object(solver,'_detect_available_gb',return_value=budget/solver._MEMORY_LIMIT_FRACTION))
        ctx.enter_context(patch.object(frequency_sweep, '_plan',side_effect=capture))
        ctx.enter_context(patch.object(frequency_sweep,'ProcessPoolExecutor',side_effect=stop))
        ctx.enter_context(options.execution_scope(worker.execution_options, limit_blas=True))
        check_run_setup(snapshot, base, worker.preflight_setup, output_frequency_count=1)
        ctx.enter_context(compact_samples())
        ctx.enter_context(linear_precision(worker.lu_precision))
        try:
            frequency_sweep.compute_parallel(solver.solve_monostatic_rcs_2d_certified, request, None, None,
                worker.execution_options, worker.lu_precision, True, 'auto', budget, recovery_directory='unopened')
        except StopBeforeWorkers:
            pass
    initial = []
    best = 1
    if width>1:
        plan = plans[-1]
        left = plan['numerical_budget_gib']
        for r in plan['records']:
            if len(initial)<width and r['memory_gib']<=left:
                initial.append(r['frequency'])
                left -= r['memory_gib']
        left = plan['numerical_budget_gib']
        feasible = 0
        for r in sorted(plan['records'],key=lambda r:r['memory_gib']):
            if feasible>=width or r['memory_gib']>left:
                break
            feasible+=1
            left-=r['memory_gib']
        best = feasible
    return dict(angles=n, cores=cores, budget_gib=budget, pool_width=width, first_frequencies_ghz=initial,
        first_count=len(initial) if width>1 else 1, max_packable=best,plans=plans)
for n in args.angles:
    worker, request = forecast_setup(n)
    with preparation_scope(), sweep_mesh_scope(frequencies):
        for cores in args.cores:
            for budget in args.budgets:
                t = time.monotonic()
                row = model(worker, request, n, cores, budget)
                metadata['scenarios'].append(row)
                args.out.write_text(json.dumps(metadata, indent=1)+'\n')
                print(n, cores, budget,row['pool_width'],row['first_frequencies_ghz'],row['max_packable'], round(time.monotonic()-t,2),flush=True)
