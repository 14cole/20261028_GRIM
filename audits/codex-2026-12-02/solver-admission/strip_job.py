"""Observe native single-frequency magnetic strip forecast, tile eligibility, and fields."""
import argparse
import json
import time
import threading
from pathlib import Path
from unittest.mock import patch
import psutil
import numpy as np

from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.setup import two_d_request
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from ghost_backend.execution import options, selection, fresh_sweep
from ghost_backend.twod.preparation import preparation_scope, sweep_mesh_scope
from ghost_backend.compressed import tile_processes

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("output",type=Path)
p.add_argument("budget",type=float)
a = p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
path = Path(__file__).with_name("magnetic-strip.geo")
snap,base = load_geometry_snapshot(str(path),{})
angles = list(range(-90,91))
req = two_d_request([1.],angles,"meters",False,"standard","monostatic",[],
                    controls=dict(factorization="compressed",mesh_strategy="global",basis_order=1,mesh_grading=False))
opts = dict(req["execution_options"],ram_budget_gib=a.budget)
args = dict(geometry_snapshot=snap, frequencies_ghz=[1.], elevations_deg=angles, geometry_units="meters",
            material_base_dir=base,max_panels=100000,solver_method=req["solver_method"])
start=time.monotonic()
observations=[]
def monitor(done):
    pr = psutil.Process()
    while not done.is_set():
        processes = {}
        for child in [pr, *pr.children(recursive=True)]:
            try: processes[child.pid] = (child.memory_info().rss, sum(child.cpu_times()[:2]))
            except (psutil.NoSuchProcess,psutil.AccessDenied): pass
        observations.append([time.monotonic()-start, processes])
        done.wait(.15)
done = threading.Event()
observer = threading.Thread(target=monitor,args=(done,))
observer.start()
info=dict(memory_budget_gib=a.budget,eligible_cpus=options.fresh_cpu_budget(),
          host_physical=psutil.cpu_count(logical=False),tiles=[],numerical_spec=dict(GHz=1, ppw="1800 fixed panels",
          angles=[-90,90,1],channels=["VV","HH"],basis="P1",mesh="specified",backend="compressed"))
prepare = tile_processes.prepare
def trace(oracle,ops):
    count,payload = prepare(oracle,ops)
    info["tiles"].append(dict(provider=type(oracle).__name__,can_use_processes=bool(getattr(oracle,"process_tiles",False)),
        groups=len(ops[0].groups),child_count=count))
    return count,payload
try:
    with options.execution_scope(opts,limit_blas=True):
        try:
            with preparation_scope(), sweep_mesh_scope([1.]):
                plan = selection.select_backend(args,opts,False)
            info["forecast_gib"] = plan["candidates"]["compressed"]["peak_gb"]
            info["forecasts"] = [
                dict(polarization=m["polarization"],panels=m["panels"],unknowns=m["unknowns"],
                     plan=m["backend_memory_plans"]["compressed"]) for m in plan["meshes"]
            ]
        except MemoryError as exc:
            info["forecast_error"] = str(exc)
        try:
            with patch.object(tile_processes,"prepare",trace):
                result=fresh_sweep.run_fresh(solve_monostatic_rcs_2d_survey,args,opts,"double",False)
            export_result_to_grim(result,str(a.output/"result.grim"),source_path=str(path))
            m=result["metadata"]
            info.update(backend=m["linear_backend"],status="published",panels=m["panel_count"],
                        order=m["polynomial_degree"],quality=m["quality_gate"],mesh_certified=m["mesh_convergence_certified"])
        except MemoryError as exc:
            info.update(status="memory_refusal",error=str(exc))
finally:
    done.set(); observer.join()
    info["wall_s"]=time.monotonic()-start
    info["peak_tree_rss_gib"]=max(sum(member[0] for member in rec.values()) for _,rec in observations)/1024**3
    info["max_tree_processes"]=max(len(rec) for _,rec in observations)
    (a.output/"summary.json").write_text(json.dumps(info,indent=2))
    (a.output/"resources.json").write_text(json.dumps(observations))
print(a.output,info.get("forecast_gib"),info["status"],info["wall_s"],info["peak_tree_rss_gib"],info["tiles"])
