"""One certified monostatic job through the shipping entry point. Holds no solver objects; measure RAM from outside.

  python cert.py <root> <geo> <GHz> <out prefix> --budget <GiB> [--mode automatic] [--recovery] [--fixed] [--order-deg D] [--start-coarsening C]
--recovery  root must be an overlay built by build_overlay*.py; installs its research_recovery module
--fixed     fixed-mesh survey entry instead (mesh_strategy global, P1), for the spot checks
"""
import argparse, json, sys, time, traceback
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument("root"); p.add_argument("geo"); p.add_argument("freq", type=float); p.add_argument("out")
p.add_argument("--budget", type=float, required=True); p.add_argument("--units", default="meters"); p.add_argument("--spy-factor", action="store_true"); p.add_argument("--subcond", action="store_true"); p.add_argument("--gmres-probe", action="store_true"); p.add_argument("--sample", action="store_true"); p.add_argument("--mode", default="automatic"); p.add_argument("--recovery", action="store_true"); p.add_argument("--fixed", action="store_true")
p.add_argument("--order-deg", type=float, default=None); p.add_argument("--extra-freq", type=float, default=None); p.add_argument("--trace", action="store_true"); p.add_argument("--start-coarsening", type=float, default=None); p.add_argument("--ballast", type=float, default=0.0); p.add_argument("--workers", default="1"); p.add_argument("--recovery-dir", default=None); p.add_argument("--ballast-late", type=float, default=0.0); p.add_argument("--interrupt-after", type=float, default=None)
a = p.parse_args(); sys.path.insert(0, str(Path(a.root) / "tools/GHOST")); sys.path.insert(0, str(Path(a.root)))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver as S
rec = dict(root=a.root, geometry=a.geo, frequency_ghz=a.freq, budget=a.budget, mode=a.mode, recovery=a.recovery, fixed=a.fixed, start_coarsening=a.start_coarsening, progress=[])
if a.recovery:
    import research_recovery; research_recovery.install(rec)
if a.order_deg is not None:                       # explicit regrouped control, same rule as regroup.py
    from types import FunctionType
    from ghost_backend.linalg import hierarchical as h
    from ghost_backend.compressed import hmatrix as hm
    old = h.spatial_order; g = dict(old.__globals__); split = FunctionType(old.__code__, g, old.__name__, old.__defaults__, old.__closure__); g["spatial_order"] = split
    def rot(xy, ids, leaf=128):
        c = np.array(xy, copy=True); t = np.deg2rad(a.order_deg); c[:, :2] = c[:, :2] @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); return split(c, ids, leaf)
    hm.spatial_order = h.spatial_order = rot
if a.start_coarsening is not None:               # reference runs only: start the controller on the mesh family a recovered job ended on
    from ghost_backend.twod import adaptive_geometry as ag
    ag.initial_coarsening = lambda snapshot: float(a.start_coarsening)
T = time.monotonic()
if a.ballast:                                     # unrelated resident memory in the same interpreter, touched so it is really resident
    _ballast = np.ones(int(a.ballast * 2**30 / 8)); rec["ballast_gib"] = a.ballast
if a.trace:                                       # observer only: record every abandoned adaptive path as it happens
    from ghost_backend.execution import failure as _f
    from ghost_backend.twod import adaptivity as _ad
    _orig = _f.adaptive_failure
    def _spy(exc, coarsening, reason, steps, transition):
        rec.setdefault("trace", []).append(dict(t=round(time.monotonic() - T, 1), transition=transition, coarsening=coarsening, error=type(exc).__name__, reason=str(reason)[:600],
            steps=[{k: (v if isinstance(v, (int, float, str, type(None))) else str(v)[:900]) for k, v in s.items() if k != "backend_selection"} for s in steps]))
        return _orig(exc, coarsening, reason, steps, transition)
    _f.adaptive_failure = _spy
    if hasattr(_ad, "adaptive_failure"): _ad.adaptive_failure = _spy
try:                                              # observer only: every regional Dense matrix admission check, with process RSS at the time
    from ghost_backend.execution import dense_memory as _dm
    from ghost_backend.twod.solver import _process_rss_bytes as _rss
    _admit = _dm.admit_regional_matrices
    def _admit_spy(dofs, count=1):
        plan = _dm.current(dofs); row = dict(t=round(time.monotonic() - T, 1), dofs=int(dofs), count=int(count), new_matrix_gib=16 * dofs * dofs * count / 2**30,
            rss_before_gib=_rss() / 2**30, plan_storage=(plan or {}).get("residual_storage"), plan_batch=(plan or {}).get("angle_batch_size"))
        rec.setdefault("admissions", []).append(row)
        try: _admit(dofs, count)
        except BaseException as exc: row.update(outcome="refused", error=type(exc).__name__, reason=str(exc), rss_after_gib=_rss() / 2**30); raise
        row.update(outcome="admitted", rss_after_gib=_rss() / 2**30)
    _dm.admit_regional_matrices = _admit_spy
except (ImportError, AttributeError):
    pass
if a.spy_factor:                                  # observer only: Compressed factor sizes, inverse builds, and the error after every refinement step / GMRES cycle
    from ghost_backend.compressed import factor as _cf
    _F = _cf.CompressedFactor; rec["factor_log"] = []
    def _log(**k): rec["factor_log"].append(dict(t=round(time.monotonic() - T, 1), **k))
    _be, _bd, _up, _cond = _F._backward_errors, _F._build, _F._upgrade_preconditioner, _F._condition
    def _be_spy(self, x, b, residual, trans):
        out = _be(self, x, b, residual, trans); e = out[0]
        _log(ev="err", n=int(self.a.n), phase=getattr(self, "_solve_phase", None), trans=int(trans), cols=int(b.shape[1]), worst=float(np.max(e)), tol=float(self.tolerance)); return out
    def _bd_spy(self, tolerance):
        t0 = time.monotonic(); _bd(self, tolerance)
        _log(ev="build", n=int(self.a.n), tol=float(tolerance), seconds=round(time.monotonic() - t0, 1), inverse_bytes=int(getattr(self.factor, "bytes", 0)), operator_bytes=int(self.a.bytes), budget=int(self.budget))
    def _up_spy(self):
        ok = _up(self); _log(ev="upgrade", n=int(self.a.n), accepted=bool(ok), detail={k: v for k, v in (self.event.get("preconditioner_upgrade") or {}).items() if isinstance(v, (int, float, str, bool))}); return ok
    def _cond_spy(self):
        t0 = time.monotonic()
        try: _cond(self)
        finally: _log(ev="condition", n=int(self.a.n), seconds=round(time.monotonic() - t0, 1), estimate=(self.diagnostics or {}).get("condition_est"), gmres_columns=int(self.event["gmres_columns"]), refinement_steps=int(self.event["refinement_steps"]))
    _F._backward_errors, _F._build, _F._upgrade_preconditioner, _F._condition = _be_spy, _bd_spy, _up_spy, _cond_spy
    from ghost_backend.compressed import hmatrix_factor as _hm
    _hb, _cb = _hm.HMatrixFactor._build, _hm.HMatrixSystem.compress_block
    _blocks = []
    def _cb_spy(self, oracle, rows, cols):
        u, v, error = _cb(self, oracle, rows, cols); _blocks.append((len(rows), len(cols), int(u.shape[1]), float(error))); return u, v, error
    def _subcond(op):                             # diagnostic only: singular values of diagonal sub-blocks of the retained operator, in tree order
        n = int(op.n); out = []
        def dense(r0, r1):
            m = r1 - r0; blk = np.empty((m, m), complex)
            for c in range(0, m, 256):
                e = np.zeros((m, min(256, m - c)), complex); e[np.arange(c, c + e.shape[1]), np.arange(e.shape[1])] = 1.
                blk[:, c:c + e.shape[1]] = op.range_matmul(r0, r1, r0, r1, e)
            return blk
        with op.product_scope():
            for name, r0, r1 in (("first half", 0, n // 2), ("second half", n // 2, n), ("first quarter", 0, n // 4), ("second quarter", n // 4, n // 2), ("first eighth", 0, n // 8), ("first 1/64", 0, n // 64)):
                sv = np.linalg.svd(dense(r0, r1), compute_uv=False)
                out.append(dict(block=name, size=r1 - r0, smax=float(sv[0]), smin=float(sv[-1]), cond=float(sv[0] / sv[-1]), below_1e6=int(np.sum(sv < sv[0] * 1e-6)), below_1e3=int(np.sum(sv < sv[0] * 1e-3))))
        return out
    def _gmres_probe(op):                         # diagnostic only: GMRES on the retained operator with no inverse at all, one random right-hand side
        from scipy.sparse.linalg import gmres, LinearOperator
        n = int(op.n); rng = np.random.default_rng(7); b = rng.standard_normal(n) + 1j * rng.standard_normal(n); hist = []; t0 = time.monotonic(); calls = [0]
        def mv(x):
            calls[0] += 1; return op.matmul(np.asarray(x, complex).reshape(n, 1), 0)[:, 0]
        with op.product_scope():
            x, info = gmres(LinearOperator((n, n), matvec=mv, dtype=complex), b, rtol=1e-12, restart=200, maxiter=4, callback=lambda r: hist.append(float(r)), callback_type="pr_norm")
            true = float(np.linalg.norm(mv(x) - b) / np.linalg.norm(b))
        return dict(n=n, info=int(info), matvecs=calls[0], seconds=round(time.monotonic() - t0, 1), true_relative_residual=true, history_every_20=[hist[i] for i in range(0, len(hist), 20)], iterations=len(hist))
    _done_sub = []
    def _hb_spy(self, tolerance):
        if a.gmres_probe and not _done_sub:
            _done_sub.append(1); _log(ev="gmres_probe", **_gmres_probe(self.a))
            raise SystemExit("gmres probe done")
        if a.subcond and not _done_sub:
            _done_sub.append(1); _log(ev="subcond", n=int(self.a.n), blocks=_subcond(self.a))
            raise SystemExit("subcond done")
        t0 = time.monotonic(); del _blocks[:]
        try: _hb(self, tolerance)
        finally:
            ev = getattr(getattr(self, "factor", None), "evidence", None) or {}
            _log(ev="hbuild", n=int(self.a.n), tol=float(tolerance), seconds=round(time.monotonic() - t0, 1), ok=self.factor is not None, inverse_bytes=int(ev.get("bytes", 0)), operator_bytes=int(self.a.bytes),
                 budget=int(self.budget), max_rank=ev.get("max_rank"), leaves=ev.get("leaves"), range_blocks=ev.get("range_blocks"), dense_fallbacks=ev.get("dense_fallbacks"), operator_tolerance=float(getattr(self.a, "tolerance", 0) or 0),
                 blocks=sorted(_blocks, reverse=True)[:14])
    _hm.HMatrixFactor._build, _hm.HMatrixSystem.compress_block = _hb_spy, _cb_spy
if a.sample:                                      # observer only: where all threads are, every 0.1 s (innermost frame and innermost ghost_backend frame)
    import threading, collections, resource
    _leaf, _ghost, _nthreads = collections.Counter(), collections.Counter(), collections.Counter(); _stop = threading.Event()
    def _sampler():
        me = threading.get_ident()
        while not _stop.wait(0.1):
            busy = 0
            for tid, fr in sys._current_frames().items():
                if tid == me: continue
                leaf = "%s:%s" % (Path(fr.f_code.co_filename).name, fr.f_code.co_name)
                if leaf in ("threading.py:wait", "thread.py:_worker", "_base.py:wait", "queue.py:get", "selectors.py:select"): continue
                busy += 1; _leaf[leaf] += 1; g = fr
                while g is not None and "ghost_backend" not in g.f_code.co_filename: g = g.f_back
                if g is not None: _ghost["%s:%s" % ("/".join(Path(g.f_code.co_filename).parts[-2:]), g.f_code.co_name)] += 1
            _nthreads[busy] += 1
    threading.Thread(target=_sampler, daemon=True).start()
    import atexit
_late = []
def progress(done, total, message):
    m = str(message)
    if a.interrupt_after is not None and time.monotonic() - T > a.interrupt_after: raise InterruptedError("Solve canceled by user.")
    if a.ballast_late and not _late:               # unrelated memory that appears after the request has started
        _late.append(np.ones(int(a.ballast_late * 2**30 / 8))); rec["ballast_late_gib"] = a.ballast_late
    if not any(k in m for k in ("solved", "deg")) and (not rec["progress"] or rec["progress"][-1][1] != m[:160]): rec["progress"].append([round(time.monotonic() - T, 1), m[:160]])
kwargs = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text())), frequencies_ghz=[a.freq] + ([a.extra_freq] if a.extra_freq else []), elevations_deg=[float(x) for x in range(0, 360, 2)],
              geometry_units=a.units, progress_callback=progress)
base = dict(opt.EFFICIENT_DEFAULTS, factorization=a.mode, ram_budget_gib=a.budget)
if a.fixed: base.update(mesh_strategy="global", basis_order=1, mesh_grading=False)
options = opt.validate_options(base); solve = S.solve_monostatic_rcs_2d_survey if a.fixed else S.solve_monostatic_rcs_2d_certified
try:
    with opt.cpu_allocation_scope(4), opt.execution_scope(options, limit_blas=True), linear_precision("double"), compact_samples():
        result = run_fresh(solve, kwargs, options, "double", not a.fixed, frequency_workers=(int(a.workers) if a.workers.isdigit() else a.workers))
    m = result["metadata"]; ad = m.get("adaptive_mesh") or {}
    def sel(s):
        s = s or {}; return {k: s.get(k) for k in ("selected", "initial_selection", "retry_order", "failed_attempts", "selection_context", "reason", "dense_peak_gib", "admission_budget_gib") if k in s}
    rec["dense_mesh_rejections"] = m.get("dense_mesh_rejections"); rec["frequency_execution"] = m.get("frequency_execution")
    from ghost_backend.runs.quality import solver_report_text
    Path(a.out + ".report.txt").write_text(solver_report_text(m))
    rec.update(outcome="published", quality_gate=(m.get("quality_gate") or {}).get("passed"), condition_est_max=m.get("condition_est_max"), residual_norm_max=m.get("residual_norm_max"),
        linear_backend=m.get("linear_backend"), panel_count=m.get("panel_count"), linear_node_count=m.get("linear_node_count"), polynomial_degree=m.get("polynomial_degree"),
        published_mesh=m.get("published_mesh"), mesh_strategy_used=m.get("mesh_strategy_used"), mesh_convergence_certified=m.get("mesh_convergence_certified"),
        mesh_convergence={k: (m.get("mesh_convergence") or {}).get(k) for k in ("passed", "reason", "max_abs_db", "complex_max_normalized", "violations")},
        adaptive=dict(used=ad.get("used"), reason=ad.get("reason"), strategy=ad.get("strategy"), fallback=ad.get("fallback"), final_backend=ad.get("final_backend"),
            steps=[dict({k: s.get(k) for k in ("polynomial_degree", "panels", "nodes", "backend", "seconds", "status", "failed_backends", "error_type", "reason", "dense_retry")}, selection=sel(s.get("backend_selection"))) for s in ad.get("steps", [])]),
        selections={k: (sel(v) if isinstance(v, dict) else v) for k, v in m.items() if "select" in k}, certification_solve_order=m.get("certification_solve_order"),
        dense_largest_system=m.get("dense_largest_system"), warnings=m.get("warnings"))
    np.savez(a.out + ".npz", **{c: np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][ch]]) for c, ch in (("TE", "VV"), ("TM", "HH"))}, freq=np.array([r.get("frequency_ghz", np.nan) for r in result["co_solved_samples"]["VV"]], float))
except BaseException as exc:
    rec.update(outcome="raised", error=type(exc).__name__, message=str(exc)[:2500], traceback=traceback.format_exc()[-3500:], diagnostics=getattr(exc, "solver_diagnostics", {}), dense_mesh_rejections=getattr(exc, "dense_mesh_rejections", None))
rec["wall_seconds"] = time.monotonic() - T
if a.sample:
    _stop.set(); ru = resource.getrusage(resource.RUSAGE_SELF); rc = resource.getrusage(resource.RUSAGE_CHILDREN)
    rec["sample"] = dict(cpu_seconds_self=ru.ru_utime + ru.ru_stime, cpu_seconds_children=rc.ru_utime + rc.ru_stime, busy_python_threads=dict(_nthreads), leaf=_leaf.most_common(25), ghost=_ghost.most_common(30))
Path(a.out + ".json").write_text(json.dumps(rec, indent=1, default=str))
steps = [(s["polynomial_degree"], s["panels"], s["nodes"], s["backend"], s["status"], [f.get("backend") for f in s["failed_backends"] or []]) for s in (rec.get("adaptive") or {}).get("steps", [])]
print(a.out, rec["outcome"], rec.get("error", ""), str(rec.get("message", ""))[:260], "| %.0f s" % rec["wall_seconds"], rec.get("linear_backend"), "panels", rec.get("panel_count"), "cert", rec.get("mesh_convergence_certified"), steps)
