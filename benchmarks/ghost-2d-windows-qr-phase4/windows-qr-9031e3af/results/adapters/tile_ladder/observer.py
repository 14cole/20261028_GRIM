"""Observe public sweeps in numerical runs only. The 361 stressor is explicitly low-level."""

import sys
import time
from contextlib import contextmanager
from unittest.mock import patch

import numpy as np

from config import LIMIT, POL, RAW, read
from metrics import dense, fetch, fingerprint, mesh_hash

clock = time.perf_counter


def support(b):
    return np.any(b != 0, axis=1)


def state(a):
    return getattr(a, "tolerance", None)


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

    def install(self):
        if self.j["profile"] == "plain":
            return
        from ghost_backend.linalg import sweep

        self.sweep = sweep
        self.solve = sweep.solve
        self.original_qr = sweep.la.qr
        self.basis = sweep._sweep_qr
        if self.j["profile"] == "capture":
            sweep._sweep_qr = self.observe_qr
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

        def checked(obj, x, b, r):
            start = clock()
            errors, sampled = checks(obj, x, b, r)
            dt = clock() - start
            if obj is f:
                assert len(errors) == b.shape[1] and np.isfinite(errors).all()
                if sampled is None:
                    assert type(f).__name__ == "CompressedFactor"
                else:
                    assert len(sampled) == b.shape[1] and np.isfinite(sampled).all()
                row["check_s"] += dt
                row["pre_rejection_s"] = clock() - self.enter
                self.checks.append(
                    dict(
                        index=row["index"],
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
            x = solve(obj, b, *args, **kw)
            dt = clock() - before
            if obj is f:
                self.calls.append(
                    dict(
                        index=row["index"],
                        count=b.shape[1],
                        seconds=dt,
                        full_width=b.shape[1] == row["logical_count"],
                        after_check=row["check_s"] > 0,
                        before=prior,
                        after=state(obj.a),
                    )
                )
            return x

        with patch.object(typ, "solve", inner), patch.object(typ, "reconstruction_errors", checked):
            yield

    def run_sweep(self, f, b, args, kw, row):
        if self.j["width"] != 361 or self.j["profile"] != "capture":
            return self.solve(f, b, *args, **kw)
        # Public validate_options caps angle batches at 256. Independently
        # supply one full-width excitation to the unchanged lower-level
        # solver and project both angular sections in the public order.
        assert len(self.angles) == 361 and self.j["feed"] and len(args) == 1
        start = row["start"]
        if start == 0:
            assert self.pending is None and b.shape[1] == 256
            feed = RAW / self.j["feed"]
            source = read(feed / "worker.json")
            assert read(feed / "input.json") == read(self.folder / "input.json")
            v = [r for r in source["batches"] if r["pol"] == row["pol"]]
            assert [r["count"] for r in v] == [256, 105] and all(r["mesh"] == row["mesh"] for r in v)
            assert np.array_equal(fetch(feed, v[0], "b"), b)
            tail = fetch(feed, v[1], "b").copy()
            joined = np.column_stack((b, tail))
            row["logical_count"] = 361
            basis = self.sweep.SweepBasis(361)
            assert basis.capacity == 256
            x = self.solve(f, joined, basis, **kw)
            self.pending = (f, state(f.a), tail, x[:, 256:].copy(), f.relative_residual[256:].copy())
            f.relative_residual = f.relative_residual[:256].copy()
            return x[:, :256].copy()
        pair, version, tail, x, rel = self.pending
        assert start == 256 and pair is f and state(f.a) == version and np.array_equal(tail, b)
        row["logical_count"] = 0
        self.pending = None
        f.relative_residual = rel
        return x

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
            x = self.run_sweep(f, b, args, kw, row)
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
        row["native_checks"] = sum(1 for c in self.checks if c["index"] == k)
        row["failed_count"] = sum(len(c["failures"]) for c in self.checks if c["index"] == k)
        if self.j["profile"] == "capture":
            f.checkpoint()
            tag = (id(f.a), state(f.a))
            r = b - f.a @ x
            assert tag == (id(f.a), state(f.a)) and np.isfinite(r).all()
            row.update(retained_r=fingerprint(r))
            for name, value in (("b", b), ("x", x), ("r", r)):
                np.save(self.folder / f"{k}-{name}.npy", value, allow_pickle=False)
        elif self.j["profile"] == "lu":
            dense(self.folder, self.j, f, b, x, row)
        self.pos += w
        self.batches.append(row)
        self.observe_s += clock() - begin - elapsed
        return x
