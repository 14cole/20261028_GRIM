"""Observe the unmodified frequency plan up to the moment of dispatch."""
from unittest.mock import patch
from pathlib import Path
import json,os,sys
sys.path.insert(0,sys.argv[1])
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options,execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d as solve
from ghost_backend.twod.samples import compact_samples

class Planned(Exception):
    pass

def stop_pool(*a,**kw):
    raise Planned('pool')
def dispatch(*a,**kw):
    original(*a,**kw)
    raise Planned('sequential')

s,d=load_geometry_snapshot(str(Path(sys.argv[1])/'ghost_backend'/'airfoil.geo'),{})
original=fs.compute_parallel
plan=fs._plan
def observe(*a,**kw):
    result=plan(*a,**kw)
    trials.append([a[4],round(a[5],3),[(v['frequency'],v['selection']['selected'],round(v['memory_gib'],4),v['cpus'],v['angle_batch_size']) for v in result]])
    return result

for mesh in ['global','adaptive']:
    for freq,budgets in [(list(range(1,11)),[4.5,8,12,15]),([.7,1.05,1.4,1.75,2.1,2.45],[4.5,8])]:
        for cap in budgets:
            trials=[]
            opt=dict(automatic_options(cap),mesh_strategy=mesh)
            args=dict(geometry_snapshot=s, material_base_dir=d, geometry_units='inches',frequencies_ghz=freq,elevations_deg=list(range(361)),compute_condition_number=True,strict_quality_gate=True)
            with compact_samples(),execution_scope(opt,limit_blas=True),patch.object(fs,'_plan',observe),patch.object(fs,'compute_parallel',dispatch),patch.object(fs.mp,'get_context',stop_pool):
                try:
                    run_fresh(solve,args,opt,'double',False,frequency_workers='auto')
                except (Planned,MemoryError) as why:
                    print(json.dumps(dict(mesh=mesh,cap=cap,maxf=max(freq),decision=str(why),trials=trials)),flush=True)
