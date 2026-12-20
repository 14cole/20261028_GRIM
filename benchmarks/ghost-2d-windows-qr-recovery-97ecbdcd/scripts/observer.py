"""Instrumentation for numerical runs only. All results stay on the original sweep and factor paths."""

import sys
import time
from contextlib import contextmanager, ExitStack
from unittest.mock import patch

import numpy as np

from config import LIMIT, POL
from metrics import dense, fingerprint, mesh_hash

clock = time.perf_counter


def support(b):
    return np.any(b != 0, axis=1)


def state(a):
    return (getattr(a, "tolerance", None), getattr(a, "assembly_generation", 0))


class Observe:
    def __init__(self, folder, j, angles):
        self.folder = folder
        self.j = j
        self.angles = angles
        self.batches = []
        self.qrs = []
        self.checks = []
        self.calls = []
        self.observe_s = 0.0
        self.pos = 0
        self.trial = None
        self.pending = None
        self.power = []
        self.refinements = []
        self.depth = 0
        self.sample_checks = []

    def install(self):
        if self.j["profile"] == "plain":
            return
        from ghost_backend.linalg import sweep

        self.sweep = sweep
        self.solve = sweep.solve
        self.original_qr = sweep.la.qr
        self.slot = "_support_qr" if hasattr(sweep, "_support_qr") else "_sweep_qr"
        self.basis = getattr(sweep, self.slot)
        if self.j["profile"] == "capture":
            setattr(sweep, self.slot, self.observe_qr)
            sweep.la.qr = self.lapack
        sweep.solve = self.observed

    def lapack(self, a, *args, **kw):
        if self.trial is None:
            return self.original_qr(a, *args, **kw)
        source, row = self.trial
        n, m = source.shape
        w = a.shape[1]
        assert w == m or (w == 64 and m >= 256)
        expected = source if w == m else source[:, np.linspace(0, m - 1, 64).astype(int)]
        mask = support(expected)
        got = a.shape[0]
        assert got <= n
        if got == n:
            matches = np.array_equal(a, expected)
        elif got == int(mask.sum()):
            matches = np.array_equal(a, expected[mask])
        else:
            active = support(source)
            matches = got == int(active.sum()) and np.array_equal(a, expected[active])
        assert matches, (a.shape, source.shape, int(mask.sum()))
        k = len(self.qrs)
        start = clock()
        out = self.original_qr(a, *args, **kw)
        took = clock() - start
        self.qrs.append(
            dict(
                index=row["index"],
                order=k,
                proposal=w != m,
                rows=n,
                columns=w,
                nonzero=int(mask.sum()),
                passed_rows=got,
                elided=n - got,
                entries_exact=matches,
                qr_s=took,
                projected_sparsity=1 - float(mask.mean()),
            )
        )
        return out

    def observe_qr(self, value, threshold, rank_limit, evidence, checkpoint, *args, **kw):
        assert self.trial is None
        row = self.current
        self.trial = value, row
        k = len(self.qrs)
        active = support(value)
        before = evidence.get("sampled_basis_accepts", 0)
        try:
            start = clock()
            q, r = self.basis(value, threshold, rank_limit, evidence, checkpoint, *args, **kw)
            elapsed = clock() - start
        finally:
            self.trial = None
        rank = q.shape[1] if q is not None else None
        leakage = None
        if rank is not None:
            leakage = float(np.max(abs(q[~active]), initial=0))
            assert q.shape == (value.shape[0], rank)
        self.power.append(
            dict(
                index=row["index"],
                start_qr=k,
                qr_calls=len(self.qrs) - k,
                rows=value.shape[0],
                active_rows=int(active.sum()),
                ncols=value.shape[1],
                threshold=float(threshold),
                rank_limit=rank_limit,
                rank=rank,
                zero_row_leakage=leakage,
                qr_stage_s=elapsed,
                sampled_accepted=evidence.get("sampled_basis_accepts", 0) - before,
            )
        )
        return q, r

    @contextmanager
    def hook(self, f, row):
        typ = type(f)
        if self.j["profile"] != "capture" or not hasattr(f, "reconstruction_errors"):
            yield
            return
        checks = typ.reconstruction_errors
        solve = typ.solve
        index = row["index"]

        def checked(obj, x, b, r):
            start = clock()
            errors, sampled = checks(obj, x, b, r)
            dt = clock() - start
            if obj is f:
                assert len(errors) == b.shape[1] and np.isfinite(errors).all()
                if sampled is not None:
                    assert len(sampled) == len(errors) and np.isfinite(sampled).all()
                if not self.depth:
                    row["check_s"] += dt
                    row["pre_rejection_s"] = clock() - self.enter
                self.checks.append(
                    dict(
                        index=index,
                        kind="correction" if self.depth else "proposal",
                        count=b.shape[1],
                        seconds=dt,
                        checked=errors.tolist(),
                        sampled=None if sampled is None else sampled.tolist(),
                        max_error=float(errors.max()),
                        failures=np.flatnonzero(errors > LIMIT).tolist(),
                    )
                )
            return errors, sampled

        def inner(obj, b, *args, **kw):
            prior = state(obj.a)
            before = clock()
            self.depth += 1
            try:
                x = solve(obj, b, *args, **kw)
            finally:
                self.depth -= 1
            if obj is f:
                self.calls.append(
                    dict(
                        index=index,
                        count=b.shape[1],
                        seconds=clock() - before,
                        full_width=b.shape[1] == row["logical_count"],
                        after_check=row["check_s"] > 0,
                        before=prior,
                        after=state(obj.a),
                    )
                )
            return x

        with ExitStack() as stack:
            stack.enter_context(patch.object(typ, "solve", inner))
            stack.enter_context(patch.object(typ, "reconstruction_errors", checked))
            if hasattr(typ, "_checked_refine"):
                original = typ._checked_refine
                get_error = typ._sheet_errors

                def refine(obj, x, b, residual, *, sheet):
                    observed = []

                    def measured(inst, solution, rhs, res):
                        v = get_error(inst, solution, rhs, res)
                        if inst is f:
                            observed.append(v.tolist())
                        return v

                    tag = state(obj.a)
                    with patch.object(typ, "_sheet_errors", measured):
                        t = clock()
                        accepted = original(obj, x, b, residual, sheet=sheet)
                        elapsed = clock() - t
                    assert tag == state(obj.a)
                    if obj is f:
                        assert observed and bool(accepted) == (max(observed[0]) > LIMIT)
                        self.refinements.append(
                            dict(
                                index=index,
                                count=x.shape[1],
                                sheet=sheet,
                                corrected=bool(accepted),
                                seconds=elapsed,
                                before=observed[0],
                                full_width=b.shape[1] == row["logical_count"],
                                after_check=row["check_s"] > 0,
                            )
                        )
                    return accepted

                stack.enter_context(patch.object(typ, "_checked_refine", refine))
            if hasattr(typ, "_tile_sampled_errors") and not hasattr(typ, "sampled_errors"):
                sample = typ._tile_sampled_errors

                def tile(obj, x, b):
                    t = clock()
                    errors = sample(obj, x, b)
                    if obj is f and errors is not None:
                        self.sample_checks.append(
                            dict(
                                index=index,
                                count=x.shape[1],
                                direct=bool(self.depth),
                                seconds=clock() - t,
                                errors=errors.tolist(),
                            )
                        )
                    return errors

                stack.enter_context(patch.object(typ, "_tile_sampled_errors", tile))
            yield

    def observed(self, f, b, *args, **kw):
        begin = clock()
        ip, start = divmod(self.pos, len(self.angles))
        assert ip < 2
        k = len(self.batches)
        n, w = b.shape
        frame = sys._getframe(1)
        assert frame.f_code.co_name == "_solve_fields"
        loc = frame.f_locals
        assert loc["start"] == start and loc["stop"] == start + w
        assert np.array_equal(loc["angles"][start : start + w], self.angles[start : start + w])
        mh = mesh_hash(loc["mesh"])
        del frame, loc
        assert np.isfinite(b).all()
        row = dict(
            index=k,
            pol=POL[ip],
            n=n,
            start=start,
            count=w,
            logical_count=w,
            active_rows=int(support(b).sum()),
            mesh=mh,
            factor=type(f).__name__,
            before=state(f.a),
            rhs=fingerprint(b),
            check_s=0.0,
            pre_rejection_s=None,
        )
        self.current = row
        before = dict(f.event.get("sweep_compression", {}))
        with self.hook(f, row):
            self.enter = clock()
            x = self.solve(f, b, *args, **kw)
            elapsed = clock() - self.enter
        after = dict(f.event.get("sweep_compression", {}))
        row.update(angular_s=elapsed, after=state(f.a), solution=fingerprint(x), sweep=after)
        assert np.isfinite(x).all() and x.shape == b.shape and row["rhs"] == fingerprint(b)
        for key in (
            "solved_columns",
            "accepted_batches",
            "fallback_batches",
            "fallback_columns",
            "basis_restarts",
            "small_batches",
            "suspended_batches",
            "reused_basis_batches",
            "sampled_basis_attempts",
            "sampled_basis_accepts",
        ):
            row[key] = int(after.get(key, 0)) - int(before.get(key, 0))
        row["retained"] = int(after.get("retained_basis_columns", 0))
        row["retry_s"] = sum(
            c["seconds"]
            for c in self.calls
            if c["index"] == k and c["full_width"] and row["fallback_batches"]
        )
        row["native_checks"] = sum(
            1 for c in self.checks if c["index"] == k and c["kind"] == "proposal"
        )
        row["failed_count"] = sum(
            len(c["failures"]) for c in self.checks if c["index"] == k and c["kind"] == "proposal"
        )
        if self.j["profile"] == "capture":
            f.checkpoint()
            tag = (id(f.a), state(f.a))
            r = b - f.a @ x
            assert tag == (id(f.a), state(f.a)) and np.isfinite(r).all()
            row.update(retained_r=fingerprint(r))
            if start == 0 and getattr(f.a, "validation", None) is not None:
                ids, values, tail = f.a.validation
                row.update(
                    tile_rows=ids.tolist(),
                    tile_sample=fingerprint(values),
                    sample_bytes=sum(x.nbytes for x in f.a.validation),
                )
                np.savez(
                    self.folder / ("validation-" + row["pol"] + ".npz"),
                    ids=ids,
                    values=values,
                    tail=tail,
                    rows=f.a.row_max,
                    error=f.a.row_error,
                )
            if hasattr(f.a, "sample_rows") and hasattr(f.a, "order"):
                row["hm_rows"] = f.a.order[f.a.sample_rows].tolist()
            for name, value in (("b", b), ("x", x), ("r", r)):
                np.save(self.folder / f"{k}-{name}.npy", value, allow_pickle=False)
        elif self.j["profile"] == "lu":
            dense(self.folder, self.j, f, b, x, row)
        self.pos += w
        self.batches.append(row)
        self.observe_s += clock() - begin - elapsed
        return x
