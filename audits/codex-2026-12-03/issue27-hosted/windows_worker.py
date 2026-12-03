"""Real 3 GHz worker on Windows under the exact published two-CPU reservation."""
import argparse
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sys
import threading
import time
import traceback

import psutil


def main():
    p=argparse.ArgumentParser()
    for name in ("root","study","witness","out"):
        p.add_argument("--"+name,required=True,type=Path)
    a=p.parse_args()
    sys.path[:0]=[str(a.root/"tools/GHOST"),str(a.witness)]
    os.environ.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",GHOST_MAX_SOLVE_GB="9")
    import numpy as np
    import witness
    from ghost_backend.compressed import runtime
    from ghost_backend.execution import frequency_sweep as pool, options
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    from ghost_backend.twod.preparation import preparation_scope,sweep_mesh_scope
    from ghost_backend.twod.solver import _solve_memory_limit_gb
    from ghost_backend.twod.assembly.native import far,near,table,library_path
    from ghost_backend.execution.memory_budget import current

    start=time.monotonic()
    process=psutil.Process()
    stop=threading.Event()
    peak={"rss":0,"private":0}
    def sample():
        while not stop.wait(.1):
            resident=private=0
            for proc in [process,*process.children(recursive=True)]:
                try:
                    memory=proc.memory_info(); resident+=memory.rss; private+=memory.private
                except (psutil.NoSuchProcess,psutil.AccessDenied):
                    continue
            peak["rss"]=max(peak["rss"],resident);peak["private"]=max(peak["private"],private)
    sampler=threading.Thread(target=sample,daemon=True);sampler.start()
    source=(a.study/"results"/"ring.geo").read_bytes()
    assert hashlib.sha256(source).hexdigest()==witness.RING_SHA256
    assert near.available() and far.tile_library() and table.library()
    data=dict(physical=psutil.cpu_count(logical=False),logical=psutil.cpu_count(),
              libraries=[Path(library_path(k)).name for k in ("near","far","table")], admissions=[])
    try:
        settings=options.validate_options(dict(options.EFFICIENT_DEFAULTS,factorization="compressed",
            mesh_strategy="global",mesh_grading=False,basis_order=1))
        args=dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(source.decode())),
                  geometry_units="meters",frequencies_ghz=witness.FREQUENCIES,elevations_deg=witness.ANGLES,
                  solver_method="auto",execution_options=settings)
        booking=json.loads((a.study/"archived"/"ring_w30.json").read_text())["worker_plans"][0]
        with options.cpu_allocation_scope(4),options.execution_scope(settings),preparation_scope(),sweep_mesh_scope(witness.FREQUENCIES):
            available=9-2*pool.WORKER_GIB
            physical_slots=min(options.blas_core_budget(),options.fresh_cpu_budget())
            assert physical_slots>=2 and _solve_memory_limit_gb()>=9
            actual=pool._plan(args,settings,False,witness.FREQUENCIES,2,available,physical_slots)
            original=pool._plan(args,settings,False,witness.FREQUENCIES,2,available,4)
        data["actual_native_plan"]=[{k:r[k] for k in ("frequency","cpus","memory_gib")} for r in actual]
        first=next(r for r in original if r["frequency"]==3)
        assert first["cpus"]==booking["cpus"]==2 and abs(first["memory_gib"]-booking["memory_gib"])<1e-8
        data["executed_record"]={k:first[k] for k in ("frequency","cpus","memory_gib")}
        data["source_of_record"]="four-core archived plan, one worker runs on the real two-core machine"
        baseline_admit=runtime.admit_tile_fallback
        def traced(oracle,*args,**kwargs):
            mem=process.memory_info()
            entry=dict(t=time.monotonic()-start,pol=getattr(oracle,"pol",None),rss_before=mem.rss,private_before=mem.private)
            data["admissions"].append(entry)
            try: return baseline_admit(oracle,*args,**kwargs)
            finally:
                mem=process.memory_info();entry.update(rss_after=mem.rss,private_after=mem.private)
                state=current()
                if state and state.plan:
                    entry["plan"]={k:state.plan.get(k) for k in ("storage_limit_bytes","operator_bytes","live_residency_adjustment_bytes","peak_bytes")}
        runtime.admit_tile_fallback=traced
        progress=witness.Progress()
        pool._initialize(multiprocessing.get_context("spawn").Event(),progress)
        payload=dict(first,solver="solve_monostatic_rcs_2d_survey",arguments=args,frequencies=witness.FREQUENCIES,
                     options=settings,precision="double",directory=None,identity=None,certified=False)
        try:
            reply=pool._compute(payload)
        except MemoryError as exc:
            match=witness.CAP_MESSAGE.fullmatch(str(exc))
            assert match and progress.vv_completed and any(f.name=="store_tile" for f in traceback.extract_tb(exc.__traceback__)),str(exc)
            data.update(outcome="retained_tile_refusal",message=str(exc),vv_completed=progress.vv_completed)
        else:
            data.update(outcome="published",vv_completed=progress.vv_completed,**witness.validate_publication(reply,first["memory_gib"]))
            fields={}
            for pol,name in (("TE","VV"),("TM","HH")):
                samples=sorted(reply["result"]["co_solved_samples"][name],key=lambda row:row["theta_inc_deg"])
                fields[pol]=np.array([complex(r["rcs_amp_real"],r["rcs_amp_imag"]) for r in samples])
            np.savez(a.out.with_suffix(".npz"),**fields)
            comparison={}
            for archived in ("ring_dense","ring_serial"):
                with np.load(a.study/"archived"/(archived+".npz")) as ref:
                    comparison[archived]={p:float(max(abs(v-ref[p][:180]))/max(abs(ref[p][:180]))) for p,v in fields.items()}
            data["vs_archived_3ghz"]=comparison
            assert max(x for pair in comparison.values() for x in pair.values())<=1e-9
    finally:
        stop.set();sampler.join()
        data.update(wall_s=time.monotonic()-start,peak_tree_bytes=peak)
        a.out.with_suffix(".json").write_text(json.dumps(data,indent=2))
        print("WINDOWS_REPLAY",json.dumps(data),flush=True)


if __name__=="__main__":
    main()
