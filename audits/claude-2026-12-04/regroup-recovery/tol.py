"""One fixed-mesh P1 monostatic solve with the hierarchical backend's tolerances changed at run time (product tree untouched).

  python tol.py --root <repo> --geo <file.geo> --freq <GHz> --out <prefix> [--factorization compressed|dense]
        [--tol 1e-6] [--solve stock|loose] [--budget 12] [--cores 4] [--dump-matrix]

--tol T        block tolerance of the hierarchical operator (stock 1e-12); sample-row limit 10 T; solve acceptance 100 T
--solve loose  also: approximate inverse no tighter than T, refinement stopped at T/100
--dump-matrix  evaluate the full coefficient matrix handed to the hierarchical operator (first polarization built) and save it
"""
import argparse, json, os, sys, time, traceback, resource
from pathlib import Path
T0 = time.perf_counter()
ap = argparse.ArgumentParser()
ap.add_argument("--root", required=True); ap.add_argument("--geo", required=True); ap.add_argument("--freq", type=float, required=True); ap.add_argument("--out", required=True)
ap.add_argument("--factorization", default="compressed"); ap.add_argument("--tol", type=float, default=None); ap.add_argument("--solve", default="stock")
ap.add_argument("--budget", type=float, default=12.0); ap.add_argument("--cores", type=int, default=4); ap.add_argument("--dump-matrix", action="store_true")
a = ap.parse_args(); sys.path.insert(0, str(Path(a.root).resolve() / "tools" / "GHOST"))
import numpy as np
now = lambda: round(time.perf_counter() - T0, 2)
rec = dict(argv=sys.argv[1:], operators=[], factors=[]); fields = {}; live = []
try:
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution import options as opt
    from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
    from ghost_backend.compressed import hmatrix as hm, hmatrix_factor as hf, factor as cf

    T = a.tol
    _init = hm.HMatrixOperator.__init__
    def init(self, oracle, coordinates, *args, **kw):
        if T is not None and len(args) < 4: kw.setdefault("tolerance", T)
        if a.dump_matrix and not os.path.exists(a.out + ".matrix.npz"):
            n = oracle.n; step = max(1, hm.QUERY_ENTRIES // n); A = np.empty((n, n), complex); t = time.perf_counter()
            for s in range(0, n, step): A[s:s + step] = oracle.get_with_error(np.arange(s, min(n, s + step)), np.arange(n))[0]
            from ghost_backend.compressed.scaling import compression_scales
            r, c, _ = compression_scales(oracle)
            np.savez(a.out + ".matrix.npz", A=A, xy=np.asarray(coordinates, float), rows=r, cols=c, kind=str(getattr(oracle, "kind", None)))
            rec["matrix_dump_seconds"] = time.perf_counter() - t; del A
        t = time.perf_counter(); _init(self, oracle, coordinates, *args, **kw)
        ev = dict(self.evidence) if hasattr(self, "evidence") else {}
        live.append((now(), time.perf_counter() - t, self))
    hm.HMatrixOperator.__init__ = init
    factors = []; _finit = hf.HMatrixFactor.__init__
    def finit(self, *args, **kw):
        factors.append(self); _finit(self, *args, **kw)
    hf.HMatrixFactor.__init__ = finit
    if T is not None:
        L = max(1e-12, 100 * T)
        hm.OPERATOR_ERROR_LIMIT = max(1e-11, 10 * T); cf.CONDITION_PROBE_BACKWARD_ERROR_LIMIT = hf.CONDITION_PROBE_BACKWARD_ERROR_LIMIT = max(1e-9, L); cf.SOLVE_BACKWARD_ERROR_LIMIT = L; hf.SOLVE_BACKWARD_ERROR_LIMIT = L
        for cls in (cf.CompressedFactor, hf.HMatrixFactor):
            def wrap(original):
                def inverse(self, rhs, trans=0, return_residual=False, limit=None):
                    return original(self, rhs, trans, return_residual, L if limit is None else max(limit, L))
                return inverse
            cls.inverse = wrap(cls.inverse)
        if a.solve == "loose":
            cf.REFINEMENT_BACKWARD_ERROR = max(3e-15, T / 100); cf.PRECONDITIONER_TOLERANCE = max(1e-8, T)
            _build = hf.HMatrixFactor._build
            hf.HMatrixFactor._build = lambda self, tolerance: _build(self, max(tolerance, min(T, 1e-6)))
        rec["patched"] = dict(block_tolerance=T, operator_error_limit=hm.OPERATOR_ERROR_LIMIT, solve_limit=L, solve=a.solve,
                              refinement=cf.REFINEMENT_BACKWARD_ERROR, preconditioner=cf.PRECONDITIONER_TOLERANCE)

    options = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=a.factorization, mesh_strategy="global", basis_order=1, mesh_grading=False, ram_budget_gib=a.budget))
    kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=[a.freq], elevations_deg=[float(x) for x in range(0, 360, 2)], geometry_units="meters")
    def collect():
        for stamp, seconds, o in live:
            ev = getattr(o, "evidence", {}) or {}
            rec["operators"].append(dict(t=stamp, seconds=seconds, n=o.n, bytes=int(o.bytes), tolerance=o.tolerance, sampled_row_error=getattr(o, "sampled_row_error", None),
                scaled_sampled_row_error=getattr(o, "scaled_sampled_row_error", None), evidence={k: v for k, v in ev.items() if isinstance(v, (int, float, str, bool, type(None)))}))
        for f in factors:
            e = getattr(f, "event", {}) or {}; inv = getattr(f, "factor", None)
            rec["factors"].append(dict(inverse_bytes=int(getattr(inv, "bytes", 0) or 0), inverse_tolerance=getattr(f, "tolerance", None),
                **{k: e.get(k) for k in ("factorizations", "refinement_steps", "max_refinements", "gmres_columns", "rhs_batches", "max_backward_error", "max_sampled_backward_error",
                                         "max_probe_sampled_backward_error", "sampled_rejection", "tightened_operator_tolerance", "coarse_rejection", "initial_preconditioner_tolerance")}))
    with cpu_allocation_scope(a.cores), execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        t = time.perf_counter()
        try:
            result = run_fresh(solve, kwargs, options, "double", False, frequency_workers=1); meta = result["metadata"]
            rec.update(outcome="published", solve_seconds=time.perf_counter() - t, quality_gate=(meta.get("quality_gate") or {}).get("passed"), panel_count=meta.get("panel_count"),
                       residual_norm_max=meta.get("residual_norm_max"), condition_est_max=meta.get("condition_est_max"), linear_backend=meta.get("linear_backend"), warnings=meta.get("warnings"),
                       runtime_profile=meta.get("runtime_profile"), hierarchical_factors=meta.get("hierarchical_factors"), compressed_factors=meta.get("compressed_factors"),
                       dense_largest_system=meta.get("dense_largest_system"))
            collect()
            for source, channel in (("VV", "TE"), ("HH", "TM")):
                fields[channel] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][source]])
        except BaseException as exc:
            collect(); rec.update(outcome="raised", solve_seconds=time.perf_counter() - t, error=type(exc).__name__, message=str(exc)[:1500], traceback=traceback.format_exc()[-3000:])
except BaseException as exc:
    rec.update(outcome="driver error", error=type(exc).__name__, message=str(exc)[:1500], traceback=traceback.format_exc()[-3000:])
rec.update(wall_seconds=now(), max_rss_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20)
if fields: np.savez(a.out + ".npz", **fields)
json.dump(rec, open(a.out + ".json", "w"), indent=1, default=str)
print(a.out, rec["outcome"], rec.get("error", ""), str(rec.get("message", ""))[:300], "| wall", rec["wall_seconds"], "rss %.2f GiB" % rec["max_rss_gib"], rec.get("linear_backend"),
      [(o["n"], round(o["bytes"] / 2**20, 1), o["tolerance"], o["sampled_row_error"]) for o in rec["operators"]])
