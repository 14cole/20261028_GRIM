"""Fault injection on small real H-matrices. The exact diagonal solves are test doubles."""

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from candidates import install
from common import OUT, write

sys.path.insert(0, str(Path.cwd()))
from ghost_backend.compressed.hmatrix import HMatrixOperator
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.linalg import sweep
from ghost_backend.twod.constants import DENSE_LINEAR_BACKWARD_ERROR_MAX


class Diagonal:
    def __init__(self, n):
        self.n = n
        self.kind = "sheet_dielectric"
        self.values = np.geomspace(0.2, 5.0, n)

    def get_with_error(self, rows, cols):
        mat = np.array((rows[:, None] == cols) * self.values[cols], complex)
        return mat, np.zeros(mat.shape)


class Sentinel:
    def __matmul__(self, c):
        raise AssertionError("Combined an expired basis with a new operator")


class Safety(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.orig = sweep.solve
        self.rebuild = HMatrixOperator.rebuild
        self.addCleanup(setattr, sweep, "solve", self.orig)
        self.addCleanup(setattr, HMatrixOperator, "rebuild", self.rebuild)
        self.observer = SimpleNamespace(
            mode="refine", profile="tests", mark=lambda k, **kw: self.events.append((k, kw))
        )
        install(self.observer, sweep)
        n = 192
        op = Diagonal(n)
        a = HMatrixOperator(op, np.column_stack((np.arange(n), np.zeros(n))), leaf=32)
        f = HMatrixFactor.__new__(HMatrixFactor)
        f.a = a
        f.diagnostics = None
        f.event = dict(
            max_backward_error=0.0, max_relative_residual=0.0, max_sampled_backward_error=0.0
        )
        f.checkpoint = lambda: None
        self.direct = []
        self.corrected = []
        self.broken = True
        self.f = f

        def exact(b, **kw):
            return b / op.values[:, None]

        def solve(b):
            self.direct.append(b.shape[1])
            if b.shape[1] == 128:
                # A whole retry must receive exactly the caller's incident batch.
                np.testing.assert_array_equal(b, self.b)
                return exact(b)
            return exact(b) * (1.00001 if self.broken else 1.0)

        def apply(r, **kw):
            self.corrected.append(r.shape[1])
            return exact(r)

        f.solve = solve
        self.exact = exact
        self.inverse = SimpleNamespace(apply=apply)
        f.factor = self.inverse
        rng = np.random.default_rng(7184)
        self.b = np.zeros((n, 128), complex)
        self.b[25:, :74] = (
            rng.normal(size=(n - 25, 3)) + 1j * rng.normal(size=(n - 25, 3))
        ) @ rng.normal(size=(3, 74))
        self.state = sweep.SweepBasis(128)
        self.f.a.verify_integrity("in test")
        self.assertEqual(DENSE_LINEAR_BACKWARD_ERROR_MAX, 1e-12)

    def solve(self):
        return sweep.solve(self.f, self.b, self.state, setting="on")

    def fallback(self):
        x = self.solve()
        self.assertEqual(self.direct[-1], 128)
        self.assertEqual(self.f.event["sweep_compression"]["fallback_columns"], 128)
        self.assertIsNone(self.state.x)
        np.testing.assert_array_equal(x, self.exact(self.b))
        self.f.verify_release()

    def test_real_sheet_equilibrated_check_and_selective_chunks(self):
        x = self.solve()
        self.assertEqual(self.corrected, [64, 10])
        self.assertEqual(len(self.direct), 1)
        self.assertLessEqual(
            max(self.f.reconstruction_errors(x, self.b, self.f.a @ x - self.b)[0]), 1e-12
        )
        np.testing.assert_array_equal(x[:, 74:], 0.0)
        self.assertEqual(self.f.event["sweep_compression"]["accepted_batches"], 1)
        self.f.verify_release()

    def test_no_error_no_correction(self):
        self.broken = False
        self.solve()
        self.assertFalse(self.corrected)
        self.assertEqual(self.f.event["sweep_compression"]["accepted_batches"], 1)

    def test_second_chunk_failure_discards_all(self):
        orig = self.inverse.apply

        def stuck(r, **kw):
            return orig(r, **kw) if r.shape[1] == 64 else np.zeros_like(r)

        self.inverse.apply = stuck
        self.fallback()
        self.assertEqual(self.corrected, [64])

    def test_sample_failure_after_apparent_repair(self):
        original = self.f.sampled_errors
        self.f.sampled_errors = (
            lambda x, b: original(x, b) if b.shape[1] == 128 else np.full(b.shape[1], 1.1e-12)
        )
        self.fallback()

    def test_nonfinite_initial_errors(self):
        self.f.sampled_errors = lambda x, b: np.full(b.shape[1], np.nan)
        self.fallback()
        self.assertFalse(self.corrected)

    def test_nonfinite_correction(self):
        self.inverse.apply = lambda r, **kw: np.full_like(r, np.inf)
        self.fallback()

    def test_numerical_failure_in_inverse(self):
        def numerical(*args, **kw):
            raise np.linalg.LinAlgError("injected")

        self.inverse.apply = numerical
        self.fallback()

    def test_rebuild_in_correction_same_tolerance(self):
        orig = self.inverse.apply

        def stale(r, **kw):
            self.f.a.rebuild(self.f.a.tolerance)
            return orig(r, **kw)

        self.inverse.apply = stale
        self.fallback()

    def test_inverse_replaced(self):
        orig = self.inverse.apply

        def replaced(r, **kw):
            self.f.factor = SimpleNamespace(apply=orig)
            return orig(r, **kw)

        self.inverse.apply = replaced
        self.fallback()

    def test_version_changed_after_last_recheck(self):
        check = self.f.reconstruction_errors

        def changed(x, b, r):
            values = check(x, b, r)
            if b.shape[1] == 10:
                self.f.a.rebuild(self.f.a.tolerance / 10)
            return values

        self.f.reconstruction_errors = changed
        self.fallback()

    def test_stale_before_new_basis_product(self):
        self.broken = False
        self.solve()
        self.state.x = Sentinel()
        self.b[10, :4] = 1.0
        old = self.f.solve

        def switch(b):
            if b.shape[1] != 128:
                self.f.a.rebuild(self.f.a.tolerance / 10)
            return old(b)

        self.f.solve = switch
        self.fallback()
        self.assertIn("stale-basis", [e[0] for e in self.events])

    def test_same_tolerance_rebuild_between_batches(self):
        self.broken = False
        self.solve()
        self.state.x = Sentinel()
        self.f.a.rebuild(self.f.a.tolerance)
        self.solve()
        self.assertIn("stale-entry", [e[0] for e in self.events])

    def test_cancellation_during_correction(self):
        def cancel():
            if self.corrected:
                raise InterruptedError("injected cancellation")

        self.f.checkpoint = cancel
        with self.assertRaises(InterruptedError):
            self.solve()
        self.assertNotIn(128, self.direct)

    def test_integrity_exception_propagates(self):
        def damaged(*args, **kw):
            raise OperatorIntegrityError("injected")

        self.inverse.apply = damaged
        with self.assertRaises(OperatorIntegrityError):
            self.solve()
        self.assertNotIn(128, self.direct)

    def test_corrupt_retained_blocks_stop_release(self):
        self.solve()
        self.f.a.near[0].checksum ^= 1
        with self.assertRaises(OperatorIntegrityError):
            self.f.verify_release()

    def test_invalid_input_still_rejected(self):
        self.b[0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "Nonfinite RHS"):
            self.solve()
        self.assertFalse(self.direct)

    def test_failed_repair_checkpoint_before_mutation(self):
        marked = []

        def checkpoint():
            if self.events and self.events[-1][0] == "repair":
                marked.append(1)
                raise InterruptedError("cancel before correction")

        self.f.checkpoint = checkpoint
        with self.assertRaises(InterruptedError):
            self.solve()
        self.assertTrue(marked)
        self.assertFalse(self.corrected)

    def test_strict_threshold_next_float(self):
        self.broken = False
        check = self.f.reconstruction_errors

        def boundary(x, b, r):
            e, s = check(x, b, r)
            if b.shape[1] == 128:
                e[0] = 1e-12
                e[1] = np.nextafter(1e-12, np.inf)
            return e, s

        self.f.reconstruction_errors = boundary
        self.solve()
        self.assertEqual(self.corrected, [1])
        self.assertEqual(self.events[0][1]["bad"], [1])

    def test_zero_rhs_columns_all(self):
        self.b.fill(0)
        x = self.solve()
        np.testing.assert_array_equal(x, self.b)
        self.assertFalse(self.corrected)

    def test_operator_replaced_same_tolerance(self):
        original = self.f.solve

        def switch(b):
            if b.shape[1] != 128:
                self.f.a = HMatrixOperator(
                    Diagonal(len(self.b)),
                    np.column_stack((np.arange(len(self.b)), np.zeros(len(self.b)))),
                    leaf=32,
                )
            return original(b)

        self.f.solve = switch
        self.fallback()
        self.assertIn("stale-basis", [event for event, _ in self.events])

    def probe_call(self, ratio):
        from experiment import generation
        from probe import probe

        b = self.b[:, :12]
        self.state.reset(b)
        self.state.research_version = generation(self.f)
        rows, den = self.f._dimensionless_denominator(self.exact(b[:, 4:5]), b[:, 4:5])
        trial = np.zeros_like(b)
        trial[0, 4] = ratio * den[0] / (rows[0] * self.state.scale[0])
        original = b.copy()
        decision = probe(self.observer, self.f, self.state, b, trial)
        np.testing.assert_array_equal(original, b)
        self.assertEqual(self.events[-1][0], "screen")
        return decision, self.events[-1][1]

    def test_probe_zero_work_and_one_column_refusal(self):
        decision, record = self.probe_call(0)
        self.assertFalse(decision)
        self.assertEqual(record["probe_columns"], 0)
        decision, record = self.probe_call(2e-12)
        self.assertTrue(decision)
        self.assertEqual(record["risk"], [4])
        self.assertEqual(self.corrected, [1])
        self.assertEqual(self.direct, [])

    def test_probe_stale_generation_is_refused(self):
        def apply(b, **kw):
            self.f.a.research_epoch = 1
            return self.exact(b)

        self.f.factor = SimpleNamespace(apply=apply)
        decision, record = self.probe_call(2e-12)
        self.assertTrue(decision)
        self.assertEqual(record["probe_reason"], "invalid-hint")

    def test_probe_integrity_and_cancellation_propagate(self):
        for error in (OperatorIntegrityError, InterruptedError):

            def interrupted(*args, **kw):
                raise error("injected")

            self.f.factor = SimpleNamespace(apply=interrupted)
            with self.assertRaises(error):
                self.probe_call(2e-12)

    def test_probe_does_not_bypass_original_check(self):
        sweep.solve = self.orig
        HMatrixOperator.rebuild = self.rebuild
        self.observer.mode = "probe"
        install(self.observer, sweep)
        # Deliberately broken basis solve after a small excitation discrepancy.
        result = sweep.solve(self.f, self.b, self.state, setting="on")
        self.assertTrue(any(k == "screen" for k, _ in self.events))
        self.assertEqual(self.direct[-1], 128)
        self.assertEqual(self.f.event["sweep_compression"]["fallback_columns"], 128)
        np.testing.assert_array_equal(result, self.exact(self.b))

    def stage_second(self, special=None):
        sweep.solve = self.orig
        HMatrixOperator.rebuild = self.rebuild
        self.observer.mode = "twice-refine"
        install(self.observer, sweep)
        original = self.inverse.apply

        def apply(r, **kw):
            x = original(r, **kw)
            if len(self.corrected) == 1:
                x[:, [2, 7, 21]] = 0
            elif len(self.corrected) == 2 and special is not None:
                return special(x)
            return x

        self.inverse.apply = apply

    def test_only_remaining_subset_gets_second_correction(self):
        self.stage_second()
        x = self.solve()
        self.assertEqual(self.corrected, [64, 3, 10])
        self.assertEqual(len(self.direct), 1)
        self.assertEqual(
            [r["indices"] for k, r in self.events if k == "second-begin"], [[2, 7, 21]]
        )
        np.testing.assert_array_equal(x[:, 74:], 0.0)
        self.assertLessEqual(
            max(self.f.reconstruction_errors(x, self.b, self.f.a @ x - self.b)[0]), 1e-12
        )
        self.f.verify_release()

    def test_second_correction_final_failure_whole_retry_no_loop(self):
        self.stage_second(np.zeros_like)
        self.fallback()
        self.assertEqual(self.corrected, [64, 3])

    def test_second_correction_sample_is_mandatory(self):
        self.stage_second()
        orig = self.f.sampled_errors
        self.f.sampled_errors = (
            lambda x, b: orig(x, b) if x.shape[1] != 3 else np.full(3, np.nextafter(1e-12, np.inf))
        )
        self.fallback()
        self.assertEqual(self.corrected, [64, 3])

    def test_second_correction_nonfinite(self):
        self.stage_second(lambda x: np.full_like(x, np.nan))
        self.fallback()
        self.assertEqual(self.corrected, [64, 3])

    def test_second_correction_generation_guard(self):
        def replace(x):
            self.f.a.rebuild(self.f.a.tolerance)
            return x

        self.stage_second(replace)
        self.fallback()
        self.assertEqual(self.corrected, [64, 3])

    def test_second_correction_inverse_guard(self):
        def replace(x):
            self.f.factor = SimpleNamespace(apply=self.inverse.apply)
            return x

        self.stage_second(replace)
        self.fallback()
        self.assertEqual(self.corrected, [64, 3])

    def test_second_correction_integrity_propagates(self):
        def reject(x):
            raise OperatorIntegrityError("injected")

        self.stage_second(reject)
        with self.assertRaises(OperatorIntegrityError):
            self.solve()
        self.assertNotIn(128, self.direct)

    def test_second_correction_cancellation_propagates(self):
        def cancel(x):
            raise InterruptedError("injected")

        self.stage_second(cancel)
        with self.assertRaises(InterruptedError):
            self.solve()
        self.assertNotIn(128, self.direct)

    def test_second_correction_admission_error_propagates(self):
        def reject(x):
            raise MemoryError("injected")

        self.stage_second(reject)
        with self.assertRaises(MemoryError):
            self.solve()
        self.assertNotIn(128, self.direct)

    def test_second_correction_numerical_failure_retries(self):
        def reject(x):
            raise np.linalg.LinAlgError("injected")

        self.stage_second(reject)
        self.fallback()
        self.assertEqual(self.corrected, [64, 3])

    def test_all_mode_source_anchors(self):
        for mode in (
            "refine",
            "twice-refine",
            "compact",
            "compact-refine",
            "mask",
            "unit",
            "balance",
            "screen",
            "probe",
            "precheck",
            "direct",
            "discard",
            "orthogonal",
        ):
            sweep.solve = self.orig
            HMatrixOperator.rebuild = self.rebuild
            self.observer.mode = mode
            install(self.observer, sweep)
            self.assertIsNot(self.orig, sweep.solve)

    def test_auto_still_suspends_after_failed_correction(self):
        # Below 512 auto would go direct without a reconstruction attempt.
        n = 840
        op = Diagonal(n)
        self.f.a = HMatrixOperator(op, np.column_stack((np.arange(n), np.zeros(n))), leaf=64)
        self.f.factor.apply = lambda r, **kw: np.zeros_like(r)
        self.b = np.zeros((n, 128), complex)
        self.b[0, :] = 1.0
        calls = []

        def solve(b):
            calls.append(b.shape[1])
            return b / op.values[:, None] * (1.00001 if b.shape[1] == 1 else 1.0)

        self.f.solve = solve
        hint = sweep.CompressionHint()
        first = sweep.solve(self.f, self.b, self.state, setting="auto", hint=hint)
        second = sweep.solve(self.f, self.b, self.state, setting="auto", hint=hint)
        np.testing.assert_array_equal(first, self.b / op.values[:, None])
        np.testing.assert_array_equal(first, second)
        self.assertEqual(calls, [1, 128, 128])
        self.assertEqual(self.f.event["sweep_compression"]["suspended_batches"], 1)
        self.assertEqual(hint.evidence()["unproductive"], 1)

    def test_reorthogonalized_combined_span(self):
        self.observer.mode = "orthogonal"
        sweep.solve = self.orig
        HMatrixOperator.rebuild = self.rebuild
        install(self.observer, sweep)
        self.broken = False
        self.solve()
        self.b[1, :10] = 1.0
        self.solve()
        q = self.state.q
        self.assertLess(np.linalg.norm(q.conj().T @ q - np.eye(q.shape[1])), 1e-12)
        self.assertIn("reorthogonalized", [event for event, _ in self.events])

    def enable_compact(self):
        self.observer.mode = "compact"
        sweep.solve = self.orig
        HMatrixOperator.rebuild = self.rebuild
        install(self.observer, sweep)
        self.broken = False

    def test_compact_full_support_preserves_original_qr(self):
        self.enable_compact()
        self.b[:25] = self.b[25:50]
        x = self.solve()
        self.assertNotIn("compact", [key for key, _ in self.events])
        np.testing.assert_allclose(x, self.exact(self.b), rtol=1e-11, atol=1e-12)
        self.f.verify_release()

    def test_compact_short_support_preserves_original_qr(self):
        self.enable_compact()
        self.b[26:] = 0
        x = self.solve()
        self.assertNotIn("compact", [key for key, _ in self.events])
        np.testing.assert_allclose(x, self.exact(self.b), rtol=1e-11, atol=1e-12)
        self.f.verify_release()

    def test_compact_nonzero_with_tiny_magnitude(self):
        self.enable_compact()
        self.b[3] = 1j * float(2**-450) * self.b[30]
        self.solve()
        self.assertIn(24, [v["skipped"] for k, v in self.events if k == "compact"])
        self.assertTrue(np.any(self.state.q[3] != 0))
        self.f.verify_release()

    def test_compact_scattered_support(self):
        self.enable_compact()
        self.b = self.b[np.random.default_rng(413).permutation(len(self.b))]
        active = np.any(self.b != 0, axis=1)
        x = self.solve()
        self.assertIn(25, [v["skipped"] for k, v in self.events if k == "compact"])
        self.assertTrue(np.all(self.state.q[~active] == 0))
        np.testing.assert_allclose(x, self.exact(self.b), rtol=1e-11, atol=1e-12)
        self.f.verify_release()

    def test_compact_still_verifies_sampled_errors(self):
        self.enable_compact()
        check = self.f.reconstruction_errors

        def fail(x, b, r):
            e, s = check(x, b, r)
            s[3] = e[3] = np.nextafter(1e-12, np.inf)
            return e, s

        self.f.reconstruction_errors = fail
        self.fallback()

    def test_compact_detects_changed_generation(self):
        self.enable_compact()
        solve = self.f.solve

        def change(b):
            if b.shape[1] < 128:
                self.f.a.research_epoch = 1
            return solve(b)

        self.f.solve = change
        self.fallback()
        self.assertIn("stale-basis", [k for k, v in self.events])

    def test_compact_qr_cancellation_propagates(self):
        from unittest.mock import patch

        self.enable_compact()
        with patch.object(sweep, "_sweep_qr", side_effect=InterruptedError("stop QR")) as action:
            with self.assertRaises(InterruptedError):
                self.solve()
            self.assertEqual(action.call_args.args[0].shape, (167, 128))
        self.assertFalse(self.direct)

    def test_reorthogonalization_declines_singular_extension(self):
        from candidates import orthogonal

        old = np.eye(12, dtype=complex)[:, :2]
        self.assertIsNone(orthogonal(old, old, np.ones((2, 4), dtype=complex)))

    def test_compact_new_support_on_later_batch(self):
        self.observer.mode = "compact-refine"
        sweep.solve = self.orig
        HMatrixOperator.rebuild = self.rebuild
        install(self.observer, sweep)
        self.broken = False
        self.solve()
        self.assertTrue(np.all(self.state.q[:25] == 0.0))
        self.b[1, :8] = 1.0
        x = self.solve()
        self.assertTrue(np.any(self.state.q[1] != 0))
        np.testing.assert_allclose(x, self.exact(self.b), rtol=1e-11, atol=1e-12)
        self.assertEqual(self.f.event["sweep_compression"]["accepted_batches"], 2)
        self.f.verify_release()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Safety)
    tests = [test.id().split(".")[-1] for test in suite]
    r = unittest.TextTestRunner(verbosity=2).run(suite)
    if not r.wasSuccessful():
        raise SystemExit(1)
    write(
        OUT / ("injection-" + os.environ.get("GHOST_HMATRIX_PROJECTION_CHECK", "0") + ".json"),
        tests,
    )
