"""One fixed-mesh fresh desktop solve with observations of the regional pair and spool."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

import numpy as np
import psutil


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("product", type=Path)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("backend", choices=["dense", "compressed"])
    parser.add_argument("budget", type=float)
    args = parser.parse_args()
    sys.path.insert(0, str(args.product.resolve() / "tools/GHOST"))
    from ghost_backend.compressed import polarization_cache as pc, runtime
    from ghost_backend.execution import memory_budget, options as opt
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.assembly.native import far, near, table
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

    assert near.available() and far.tile_library() and table.library()
    start = time.perf_counter()
    phase = []
    pairs, reloads = [], []
    native_regional, native_pair = runtime._regional, pc.build_pair
    native_load, native_admit = pc.SpooledOperator.load, memory_budget.admit_reload
    process = psutil.Process()

    def regional(mesh, infos, pol, *args, **kwargs):
        phase.append(pol)
        try:
            return native_regional(mesh, infos, pol, *args, **kwargs)
        finally:
            phase.pop()

    def pair(oracle, *args, **kwargs):
        entry = dict(polarization=phase[-1] if phase else None, oracle=type(oracle).__module__+"."+type(oracle).__name__,
                     unknowns=[o.n for o in oracle.oracles],assembly_budget_bytes=kwargs.get("budget"))
        pairs.append(entry)
        result = native_pair(oracle, *args, **kwargs)
        entry.update(classes=[type(o).__name__ for o in result],
                     operator_bytes=[o.bytes for o in result], spool_bytes=result[1].spool_bytes)
        return result

    def load(operator):
        if operator.loaded:
            return native_load(operator)
        entry = dict(polarization=phase[-1] if phase else None, spool_bytes=operator.spool_bytes,
                     rss_before=process.memory_info().rss, admissions=0)
        reloads.append(entry)
        try:
            result = native_load(operator)
        except Exception as exc:
            entry.update(outcome="refused", message=str(exc))
            raise
        entry.update(outcome="loaded", loaded=operator.loaded, rss_after=process.memory_info().rss)
        return result

    def admit(payload, *args, **kwargs):
        entry = reloads[-1] if reloads and "outcome" not in reloads[-1] else None
        if entry is None:
            return native_admit(payload,*args,**kwargs)
        entry["admissions"] += 1
        if entry["admissions"] != 1:
            return native_admit(payload,*args,**kwargs)
        workspace = kwargs.get("workspace",args[0] if args else 16*1024**2)
        entry["first_request_bytes"], entry["rss_at_first_admission"] = payload+workspace,process.memory_info().rss
        try:
            return native_admit(payload,*args,**kwargs)
        finally:
            state = memory_budget.current()
            if state and state.last:
                values = state.last
                entry["modeled_process_geometry_bytes"]=(state.plan or {}).get("process_geometry_bytes")
                entry["initial_check"] = {k:values.get(k) for k in (
                    "binding_constraint","check_units","limit_gib","stable_reservation_gib","limits_gib","owned_numeric_gib")}

    runtime._regional, pc.build_pair, pc.SpooledOperator.load, memory_budget.admit_reload = regional,pair,load,admit
    opts = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=args.backend,
        mesh_strategy="global", basis_order=1, mesh_grading=False, compressed_storage_mib=0, ram_budget_gib=args.budget,
        compressed_far_method="verified_cur" if args.backend=="compressed" else "full"))
    geometry = args.geometry.read_bytes()
    config = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(geometry.decode())),
                  geometry_units="meters", frequencies_ghz=[10.], elevations_deg=list(range(0,360,2)))
    response = dict(backend=args.backend,budget=args.budget,methods=opts,geometry_sha256=hashlib.sha256(geometry).hexdigest(),
                    pairs=pairs,reloads=reloads)
    try:
        with opt.cpu_allocation_scope(2), opt.execution_scope(opts,limit_blas=True),linear_precision("double"),compact_samples():
            result=run_fresh(solve_monostatic_rcs_2d_survey,config,opts,"double",False,frequency_workers=1)
        meta=result["metadata"]
        assert meta["quality_gate"]["passed"]
        field={}
        for pol,label in (("TE","VV"),("TM","HH")):
            rows=sorted(result["co_solved_samples"][label],key=lambda row:row["theta_inc_deg"])
            assert [r["theta_inc_deg"] for r in rows]==config["elevations_deg"]
            assert all(r["frequency_ghz"]==10 for r in rows)
            field[pol]=np.array([complex(r["rcs_amp_real"],r["rcs_amp_imag"]) for r in rows])
            assert np.isfinite(field[pol]).all()
        np.savez(args.prefix.with_suffix(".npz"),**field)
        response.update(outcome="published", solver_backend=meta["linear_backend"], discrete_gate=meta["quality_gate"]["passed"],
                        panels=meta["panel_count"], residual=meta["residual_norm_max"], actual_unknowns=meta.get("dense_largest_system"))
    except MemoryError as exc:
        response.update(outcome="refused",message=str(exc),trace=traceback.format_exc().splitlines()[-8:])
    response["solver_wall_s"]=time.perf_counter()-start
    args.prefix.with_suffix(".json").write_text(json.dumps(response,indent=2,default=str))


if __name__=="__main__":
    main()
