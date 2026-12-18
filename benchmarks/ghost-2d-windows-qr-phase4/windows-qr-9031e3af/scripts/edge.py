"""Adversarial input and recovery checks. No threshold, forecast or sampling overrides."""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from unittest.mock import patch

from config import CANDIDATE, CONTROL, LIMIT, check, environment, setup
from tables import write


def fingerprint(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def proposals(sweep, np, n):
    rng = np.random.default_rng(222818)
    results = []

    def run(label, x, limit, active, layout):
        assert x.dtype == np.complex128 and np.isfinite(x).all()
        legacy = sweep._sweep_qr
        threshold = 2.0e-15 * max(sweep._frobenius_norm(x), 1.0e-300)
        before = fingerprint(x)
        total, width = x.shape
        expected = active >= width and active < total and limit > 0
        mask = np.any((x.real != 0) | (x.imag != 0), axis=1)
        assert int(mask.sum()) == active
        event = {}
        passed = []

        def inner(a, *args):
            if not expected:
                assert a is x
            else:
                assert a.tobytes() == x[mask].tobytes()
            passed.append(len(a))
            return legacy(a, *args)

        with patch.object(sweep, "_sweep_qr", inner):
            q, r = sweep._support_qr(x, threshold, limit, event, lambda: None)
        assert fingerprint(x) == before
        assert passed == ([] if not limit else [active if expected else total])
        assert event.get("support_qr_attempts", 0) == int(expected)
        assert event.get("support_rows_skipped", 0) == (total - active if expected else 0)
        if not expected:
            prior = legacy(x, threshold, limit, {}, lambda: None)
            assert (q is None) == (prior[0] is None)
            if q is not None:
                assert np.array_equal(q, prior[0]) and np.array_equal(r, prior[1])
        error = leakage = None
        if q is not None:
            assert q.shape[0] == total and q.shape[1] <= limit and r.shape == (q.shape[1], width)
            leakage = float(np.max(np.abs(q[~mask]), initial=0))
            if expected:
                assert leakage == 0
            error = float(sweep._frobenius_norm(q @ r - x) / max(sweep._frobenius_norm(x), 1.0e-300))
            assert error <= 1.0e-14
        results.append(
            dict(
                threads=n,
                test=label,
                layout=layout,
                width=width,
                n=total,
                active=active,
                limit=limit,
                rank=None if q is None else q.shape[1],
                shortened=expected,
                passed_rows=passed[0] if passed else 0,
                original_intact=True,
                selection_exact=True,
                q_zero_leakage=leakage,
                relative_error=error,
                hash_input=before,
                hash_q=fingerprint(q) if q is not None else None,
                **event,
            )
        )

    tiny = np.nextafter(0.0, 1.0)
    assert tiny > 0
    for m in (24, 64, 128, 192, 256, 361):
        total = 2 * m + 31
        for order in ("C", "F"):

            def rand(shape):
                return rng.standard_normal(shape) + 1j * rng.standard_normal(shape)

            a = rand((total, 5)) @ rand((5, m))
            ids = rng.permutation(total)
            for count in (0, m - 1, m, m + 1, total - 1, total):
                x = np.zeros_like(a, order=order)
                x[ids[:count]] = a[ids[:count]]
                label = (
                    "unoccupied"
                    if count == 0
                    else "few"
                    if count < m
                    else "equal"
                    if count == m
                    else "full"
                    if count == total
                    else "sparse"
                )
                run(label, x, 12, count, order)
            x = np.zeros_like(a, order=order)
            x[ids[:m]] = a[ids[:m]]
            x[ids[m]] = complex(-0.0, -0.0)
            run("signedZeros", x, 12, m, order)
            for k, t in enumerate(
                [
                    complex(tiny, 0.0),
                    complex(0.0, -tiny),
                    complex(1.0e-300, -1.0e-300),
                    complex(0.0, 1.0e-80),
                    complex(1.0e-25, 0.0),
                ]
            ):
                x[ids[m + k], k + 1] = t
                run(
                    ("subnormalReal", "subnormalImag", "tinyComplex", "weakImag", "weakReal")[k],
                    x,
                    12,
                    m + k + 1,
                    order,
                )
            run("rankLimited", x, 2, m + 5, order)
            assert results[-1]["rank"] is None
            run("noCapacity", x, 0, m + 5, order)
            x[ids[m + 5 :], 3] = complex(0.0, tiny)
            run("tinyFullSupport", x, 12, total, order)
    return results


def controls(sweep, np, n, enabled):
    # A synthetic diagonal solve tests fallback semantics without touching a product threshold.
    rng = np.random.default_rng(25)

    class Operator:
        tolerance = 1.0e-12
        multiplier = 1.0

        def __len__(self):
            return 768

        def __matmul__(self, v):
            return self.multiplier * v

    class Factor:
        diagnostics = None

        def __init__(self):
            self.a = Operator()
            self.event = dict(max_backward_error=0.0, max_relative_residual=0.0)
            self.support_qr = enabled
            self.counts = []
            self.checks = 0
            self.damage = self.rebuild = self.nonfinite = self.stop = False

        def checkpoint(self):
            if self.stop:
                raise InterruptedError

        def solve(self, b):
            self.counts.append(b.shape[1])
            if self.rebuild:
                self.a.tolerance = 5.0e-13
                self.a.multiplier = 2.0
                self.rebuild = False
            x = b / self.a.multiplier
            if self.damage:
                x = x.copy()
                x[-1, 0] += 1.0e-5
                self.damage = False
            return x

        def reconstruction_errors(self, x, b, r):
            self.checks += 1
            err = np.max(abs(r), axis=0) / np.maximum(
                np.max(abs(x), axis=0) * self.a.multiplier + np.max(abs(b), axis=0), 1.0e-300
            )
            if self.nonfinite:
                err[-1] = np.nan
            return err, err.copy()

    def block(ids, k=6):
        a = np.zeros((768, k), complex)
        a[ids] = rng.normal(size=a[ids].shape) + 1j * rng.normal(size=a[ids].shape)
        b = a @ (rng.normal(size=(k, 64)) + 1j * rng.normal(size=(k, 64)))
        b[:, 4] = 0
        return b

    x = block(slice(1, 200))
    y = block(slice(400, 580))
    rows = []
    for key in (
        "changing",
        "rejection",
        "nonfiniteCheck",
        "versionDuring",
        "versionBefore",
        "owner",
        "disabledRHS",
        "cancel",
        "nonfiniteInput",
        "zero",
        "rankLimit",
        "full",
    ):
        b = sweep.SweepBasis(64)
        f = Factor()

        def solve(z, mode="auto"):
            before = fingerprint(z)
            u = sweep.solve(f, z, b, setting=mode)
            assert np.isfinite(u).all() and fingerprint(z) == before
            assert np.all(u[:, np.all(z == 0, axis=0)] == 0)
            relative = np.max(abs(f.a @ u - z), axis=0) / np.maximum(
                np.max(abs(z), axis=0) + np.max(abs(f.a @ u), axis=0), 1.0e-300
            )
            assert np.all(relative <= LIMIT)
            return fingerprint(u)

        result = None
        if key in ("changing", "versionDuring", "versionBefore", "owner"):
            solve(x)
            assert b.q.shape == (768, 6)
            if key == "versionDuring":
                f.rebuild = True
            if key == "versionBefore":
                f.a.tolerance = 5.0e-13
                f.a.multiplier = 2.0
            if key == "owner":
                f = Factor()
                f.a.multiplier = 3.0
            result = solve(y)
            if key == "versionDuring":
                assert f.counts == [6, 6, 64] and b.q is None
            else:
                assert b.q.shape[1] == (12 if key == "changing" else 6)
                if enabled:
                    assert not b.q[:1].any() and not b.q[200:400].any() and not b.q[580:].any()
        if key in ("rejection", "nonfiniteCheck"):
            f.damage = key == "rejection"
            f.nonfinite = key == "nonfiniteCheck"
            result = solve(x)
            assert f.counts == [6, 64] and b.q is None and result == fingerprint(x)
        if key == "disabledRHS":
            result = solve(x, "off")
            assert f.counts == [64] and f.checks == 0
        if key == "full":
            result = solve(block(slice(None)))
        if key == "cancel":
            f.stop = True
            try:
                solve(x)
            except InterruptedError:
                pass
            else:
                raise AssertionError(key)
            assert not f.counts
        if key == "nonfiniteInput":
            bad = x.copy()
            bad[0, 0] = np.nan
            try:
                solve(bad)
            except ValueError as e:
                assert "Nonfinite RHS" in str(e)
            else:
                raise AssertionError(key)
            assert not f.counts
        if key == "zero":
            z = np.zeros_like(x)
            result = solve(z)
            assert f.counts == [64]
        if key == "rankLimit":
            result = solve(block(slice(1, 200), 40))
            assert f.counts == [64]
        event = f.event.get("sweep_compression", {})
        if key in ("versionDuring", "nonfiniteCheck", "rejection"):
            assert event["fallback_batches"] == 1 and event["fallback_columns"] == 64
        if key == "full" or not enabled:
            assert "support_qr_attempts" not in event
        rows.append(
            dict(
                threads=n,
                enabled=enabled,
                test=key,
                counts=f.counts,
                checks=f.checks,
                solution=result,
                **event,
            )
        )
    return rows


def main(n):
    check(CONTROL)
    check(CANDIDATE)
    setup(CANDIDATE)
    import numpy as np
    from ghost_backend.execution.options import hmatrix_support_qr, validate_options
    from ghost_backend.linalg import sweep

    for setting, p in (("", False), ("0", False), ("1", True)):
        with patch.dict(os.environ, GHOST_HMATRIX_SUPPORT_QR=setting):
            assert hmatrix_support_qr() == p
    with patch.dict(os.environ, GHOST_HMATRIX_SUPPORT_QR="auto"):
        try:
            validate_options({})
        except ValueError as e:
            assert "SUPPORT_QR" in str(e)
        else:
            raise AssertionError("invalid value")
    try:
        validate_options({"angle_batch_size": 361})
    except ValueError as e:
        assert "256" in str(e)
    else:
        raise AssertionError("361 accepted as public option")
    for num in (1, 2, 3):
        calls = []

        def halt():
            calls.append(True)
            if len(calls) == num:
                raise InterruptedError

        a = np.zeros((640, 256), complex)
        a[30:400] = 1
        try:
            sweep._support_qr(a, 1.0e-13, 32, {}, halt)
        except InterruptedError:
            assert len(calls) == num
        else:
            raise AssertionError("checkpoint suppressed")
    a = proposals(sweep, np, n)
    b = controls(sweep, np, n, False) + controls(sweep, np, n, True)
    write(f"tests/selection-{n}", a)
    write(f"tests/safeguards-{n}", b)
    print(n, "threads", len(a), "selection checks", len(b), "recovery and state tests; all passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--threads", type=int, choices=(1, 4))
    a = p.parse_args()
    if a.threads:
        main(a.threads)
    else:
        for n in (1, 4):
            subprocess.run(
                [sys.executable, "-B", __file__, "--threads", str(n)],
                env=environment(n, "standard", "qr"),
                check=True,
            )
