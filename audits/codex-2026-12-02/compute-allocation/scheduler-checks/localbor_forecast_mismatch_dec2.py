from unittest.mock import patch
from pathlib import Path
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.bor.dispatch import estimate_bor_resources
from ghost_backend.execution import options
from ghost_backend.hpc.scheduler import decimal_gb_to_gib, assembly_threads_for_unit
from ghost_backend.twod import solver
path = Path(solver.__file__).resolve().parents[1] / 'geometry/geometries/coating_examples/bor_outer_envelope.geo'
snap,mat=load_geometry_snapshot(path,{})
with patch.object(options,'_usable_logical_cpus',return_value=32),patch.object(options,'physical_core_count',return_value=32),patch.object(solver,'_solve_memory_limit_gb',return_value=28.8):
    rows={}
    for n in (1,2,3,4,5,6,7,8,9,10):
        rows[n]={}
        for c in (32,16,8,4):
            with options.cpu_allocation_scope(c):
                x=estimate_bor_resources(snap,n,list(range(181)),geometry_units='inches',material_base_dir=mat,workers=4,bor_options={},fine_factor=1.5)
            rows[n][c]=decimal_gb_to_gib(x['estimated_peak_gb'])
    print('GiB range at CPU count', {c:(round(min(r[c] for r in rows.values()),3),round(max(r[c] for r in rows.values()),3)) for c in rows[1]})
    print('max CPU grant with 24 GiB budget/8 slot pool, already-priced (32 CPUs) current local:',set(assembly_threads_for_unit(32,8,24,r[32]) for r in rows.values()))
    print('eight heaviest four-CPU forecasts total GiB',sum(sorted([r[4] for r in rows.values()],reverse=True)[:8]))
