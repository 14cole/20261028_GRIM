"""Small recorder fixtures for split batches, refusals and stale generations."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from common import OUT, load, write
from experiment import generation
from trials import audit, snapshot


class Factor:
    def __init__(self):
        self.a = np.eye(6)

    def checkpoint(self):
        pass

    def _dimensionless_denominator(self, x, b):
        return np.ones(len(x)), np.ones(b.shape[1])

    def physical_errors(self, x, b, r):
        return np.max(abs(r), axis=0)

    def backward_errors_by_column(self, x, b, r):
        z = self.physical_errors(x, b, r)
        return z, z


class TrialTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(dir=OUT)
        self.addCleanup(self.tmp.cleanup)
        root = self.path = Path(self.tmp.name)
        self.f = Factor()
        z = generation(self.f)
        self.obs = SimpleNamespace(
            out=root,
            batches=[dict(start=0, count=361, events=[]), dict(start=0, count=256, events=[])],
            batch=dict(
                start=256,
                count=105,
                angles=list(range(256, 361)),
                before=z,
                after=z,
                events=[dict(name="repaired")],
            ),
        )
        self.b = (np.arange(6 * 105).reshape(6, 105) + 1j) * 1e-9

    def record(self):
        bad = np.arange(15, 84)
        for stage, sel in enumerate([np.arange(105), bad[:64], bad[19:41], bad[64:]]):
            xx = self.b[:, sel].copy()
            if stage == 0:
                xx[:, bad] += 1.0e-7
            if stage == 1:
                xx[:, 19:41] += 1.0e-10
            rr = xx - self.b[:, sel]
            e = np.max(abs(rr), axis=0)
            scope = dict(which=sel if stage != 2 else bad[:64], sub=np.arange(19, 41))
            snapshot(
                self.obs,
                self.f,
                ["solve", "repair", "second", "repair"][stage],
                scope,
                xx,
                self.b[:, sel],
                rr,
                e,
                e,
                1.0e-12,
            )
        write(self.path / "batches.json", [*self.obs.batches, self.obs.batch])

    def inspect(self):
        for first, last in [(0, 5), (5, 44), (44, 105)]:
            cols = self.b[:, first:last]
            audit(
                "fixture",
                self.path,
                self.path,
                self.f,
                1,
                slice(first + 256, last + 256),
                cols,
                cols,
                cols,
            )
        return load(self.path / "trial-errors.json")

    def test_sheet_recheck_is_separate_from_angular_columns(self):
        x = self.b[:, :4].copy()
        observed = np.full(4, 1.1e-12)
        snapshot(self.obs, self.f, "_sheet_refine", {}, x, x, x, observed, observed, 1.0e-12)
        self.assertFalse(list(self.path.glob("trial-*.npz")))
        self.assertTrue(np.all(observed == 1.1e-12))
        with self.assertRaises(AssertionError):
            snapshot(self.obs, self.f, "unrecognized", {}, x, x, x, observed, observed, 1.0e-12)

    def test_split_dense_chunks(self):
        self.record()
        q = self.inspect()
        self.assertEqual(len(q), 69 + 69 + 22)
        self.assertEqual(sum(r["accepted"] for r in q), 69)
        self.assertEqual(sum(r["dense_failed"] for r in q), 91)
        self.assertEqual(sorted(r["angle"] for r in q if r["step"] == 2), list(range(290, 312)))
        self.assertTrue(all(r["discrepancy_equilibrated"] == 0 for r in q))

    def test_full_retry_discards_passing_columns(self):
        self.obs.batch["events"] = [dict(name="unrecovered")]
        self.record()
        self.assertFalse(any(r["accepted"] for r in self.inspect()))

    def test_rhs_identification(self):
        self.record()
        self.b[:, 15] += 1.0e-18
        with self.assertRaises(AssertionError):
            self.inspect()

    def test_generation_change(self):
        self.f = Factor()
        with self.assertRaises(AssertionError):
            self.record()


if __name__ == "__main__":
    unittest.main(verbosity=2)
