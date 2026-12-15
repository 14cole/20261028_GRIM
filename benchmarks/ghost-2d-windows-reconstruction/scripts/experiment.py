"""Light instrumentation only for stock. Candidate hooks are installed in their own processes."""

import sys
from time import perf_counter

import numpy as np
import psutil
from common import write


def generation(f):
    a = f.a
    return (
        id(a),
        getattr(a, "tolerance", None),
        id(getattr(a, "evidence", None)),
        id(getattr(a, "sample_values", None)),
        getattr(a, "research_epoch", 0),
    )


class Observer:
    def __init__(self, out, mode, profile):
        self.out = out
        self.mode = mode
        self.profile = profile
        self.position = None
        self.batches = []
        self.batch = None
        self.proc = psutil.Process()
        self.capture = None

    def mark(self, name, **extra):
        now = perf_counter()
        mem = self.proc.memory_info()
        self.batch["events"].append(
            dict(name=name, t=now, rss=mem.wset, private=mem.private, peak=mem.peak_wset, **extra)
        )

    def install(self):
        from ghost_backend.compressed.factor import CompressedFactor
        from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
        from ghost_backend.linalg import sweep
        from ghost_backend.twod.constants import (
            DENSE_LINEAR_BACKWARD_ERROR_MAX as limit,
        )

        assert limit == 1e-12
        if self.mode != "stock":
            from candidates import install

            install(self, sweep)
        solve = sweep.solve
        original_linear = HMatrixFactor.solve, CompressedFactor.solve
        original_check = HMatrixFactor.reconstruction_errors, CompressedFactor.reconstruction_errors

        def call(factor, rhs, basis_state=None, setting=None, hint=None):
            if self.batch is not None:
                raise RuntimeError("Concurrent sweeps not supported by this single-job probe")
            frame = sys._getframe(1)
            try:
                if frame.f_code.co_name == "_solve_fields":
                    loc = frame.f_locals
                    start, stop = loc["start"], loc["stop"]
                    angles = loc["angles"][start:stop].tolist()
                    del loc
                else:
                    start = 0
                    angles = list(range(rhs.shape[1]))
            finally:
                del frame
            self.batch = record = dict(
                position=self.position,
                number=len(self.batches),
                label=factor.label,
                operator=type(factor).__name__,
                n=rhs.shape[0],
                count=rhs.shape[1],
                start=start,
                angles=angles,
                before=generation(factor),
                events=[],
            )
            self.mark("start")
            try:
                x = solve(factor, rhs, basis_state, setting=setting, hint=hint)
                self.mark("end")
                record.update(
                    after=generation(factor),
                    compression=dict(factor.event.get("sweep_compression", {})),
                )
                if self.capture is not None:
                    self.capture(factor, rhs, x, record)
                return x
            except BaseException as exc:
                self.mark("exception", error=type(exc).__name__)
                raise
            finally:
                self.batches.append(record)
                self.batch = None
                write(self.out / "batches.json", self.batches)

        def apply(f, b):
            linear = original_linear[0 if isinstance(f, HMatrixFactor) else 1]
            if self.batch is None:
                return linear(f, b)
            self.mark("solve", columns=b.shape[1], version=generation(f))
            x = linear(f, b)
            self.mark("solved", version=generation(f))
            return x

        def check(f, x, b, r):
            verify = original_check[0 if isinstance(f, HMatrixFactor) else 1]
            if self.batch is None:
                return verify(f, x, b, r)
            caller = sys._getframe(1).f_code.co_name
            self.mark("check", columns=b.shape[1], caller=caller)
            errors, sampled = verify(f, x, b, r)
            failed = (~np.isfinite(errors)) | (errors > limit)
            self.mark(
                "checked",
                columns=b.shape[1],
                caller=caller,
                bad=np.flatnonzero(failed).tolist(),
                maximum=float(np.max(errors)) if np.isfinite(errors).all() else None,
                sampled=float(np.max(sampled))
                if sampled is not None and np.isfinite(sampled).all()
                else None,
            )
            if (
                self.profile == "capture"
                and self.mode == "twice-refine"
                and isinstance(f, HMatrixFactor)
            ):
                from trials import snapshot

                snapshot(
                    self, f, caller, sys._getframe(1).f_locals, x, b, r, errors, sampled, limit
                )
            if self.profile == "diagnose" and caller == "solve" and sampled is not None:
                from diagnose import decompose

                decompose(self, f, sys._getframe(1).f_locals, errors, sampled)
                self.mark("diagnosed")
            return errors, sampled

        CompressedFactor.solve = apply
        CompressedFactor.reconstruction_errors = check
        HMatrixFactor.solve = apply
        HMatrixFactor.reconstruction_errors = check
        sweep.solve = call

    def finish(self):
        assert self.batches and self.batch is None
        write(self.out / "batches.json", self.batches)
