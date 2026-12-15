"""Recorder checks on a known residual and a nonidentity order, with GHOST's row sampler."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import norm_check
import numpy as np
from common import OUT, check, write
from experiment import generation


class Operator:
    def __init__(self, draw):
        self.tree = SimpleNamespace(
            left=np.array([1, -1, -1]), start=np.array([0, 0, 16]), stop=np.array([32, 16, 32])
        )
        self.order = np.arange(32)[::-1]
        self.validation_seed = 91
        self.sample_rows = draw(self.tree, 2, np.random.default_rng(self.validation_seed))
        self.operator_norm = 1.0

    def __matmul__(self, x):
        return x


class HMatrixFactor:
    def __init__(self, draw):
        self.a = Operator(draw)

    def checkpoint(self):
        pass

    def _dimensionless_denominator(self, x, b):
        return 2 * np.ones(len(x)), np.ones(x.shape[1])

    def sampled_errors(self, x, b):
        return np.zeros(x.shape[1])


class MetricTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(check("CONTROL")))
        cls.addClassCleanup(sys.path.pop, 0)
        from ghost_backend.compressed.hmatrix import _validation_rows

        cls.draw = staticmethod(_validation_rows)

    def setUp(self):
        tmp = TemporaryDirectory(dir=OUT)
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.object(norm_check, "OUT", root))
        self.factor = f = HMatrixFactor(self.draw)
        z = generation(f)
        self.x = np.ones((32, 18), np.complex128)
        self.record = dict(before=z, after=z, start=0, angles=list(range(18)))
        masks = (
            "direct",
            "stock",
            "compact",
            "balance",
            "orthogonal",
            "refine",
            "twice-refine",
            "probe",
        )
        for seed, mode in enumerate(masks, 1):
            base = root / f"capture-test-{mode}"
            base.mkdir()
            m = dict(
                operator="hmatrix",
                validation_sampling="stratified_random",
                validation_seed=seed,
                sampled_rows=2,
            )
            write(base / "meta.json", dict(compressed_factors=[dict(compressed=m)] * 2))
        direct = root / "capture-test-direct"
        for kind, value in (("x", self.x), ("b", self.x), ("r", self.x * 0)):
            np.save(direct / f"channel-0-{kind}.npy", value)
        dense = root / "audit-rows-test"
        dense.mkdir()
        write(dense / "done.json", dict(profile="audit-+direct"))
        for folder in (direct, dense, root):
            write(folder / "spec.json", dict(case="test"))
        index = f.a.order[f.a.sample_rows]
        self.hit = int(index[0])
        self.miss = next(i for i in range(32) if i not in index)
        residual = np.zeros_like(self.x)
        residual[self.hit, 16] = 1e-12j
        residual[self.miss, 17] = 1e-12
        for first, last in ((0, 5), (5, 18)):
            norm_check.save(dense / "row-profile-0.json", first, residual[:, first:last])
        self.recorder = norm_check.Compare("test", root)

    def capture(self):
        self.recorder(self.factor, self.x, self.x, self.record)

    def test_draws_in_physical_order(self):
        self.capture()
        hit, miss = self.recorder.records[16:18]
        for r in (hit, miss):
            self.assertEqual(r["rows_above"], 1)
            self.assertEqual(r["physical"], 5e-13)
            self.assertEqual(r["maximum"], 2e-12)
        self.assertEqual(hit["sampled_in_dense"], 2e-12)
        self.assertEqual(hit["worst_row"], self.hit)
        self.assertEqual(miss["sampled_in_dense"], 0.0)
        self.assertEqual(miss["worst_row"], self.miss)
        self.assertEqual(len(self.recorder.replays), 9)
        for r in self.recorder.replays:
            a = self.factor.a
            chosen = a.order[self.draw(a.tree, 2, np.random.default_rng(r["seed"]))]
            self.assertEqual(r["fails"], int(self.hit in chosen) + int(self.miss in chosen))

    def test_high_band_dispositions_across_dense_partitions(self):
        import hh_metric
        from common import load

        root = norm_check.OUT
        self.enterContext(patch.object(hh_metric, "OUT", root))
        f = self.factor
        old = root / "capture-test-refine"
        write(old / "spec.json", dict(case="test"))
        full = np.ones((32, 361), np.complex128)
        for key in ("x", "b"):
            np.save(old / f"channel-1-{key}.npy", full)
        for a, b in ((0, 256), (256, 361)):
            events = [dict(name="checked", caller="solve")]
            if a:
                events.extend(
                    [
                        dict(name="repair", bad=[0, 12, 13]),
                        dict(name="second-begin", indices=[13]),
                        dict(name="repaired"),
                    ]
                )
            rec = dict(self.record, start=a, angles=list(range(a, b)), events=events)
            hh_metric.capture("test", root, f, full[:, a:b], full[:, a:b], rec)
        residual = full * 0
        residual[self.hit, 256] = 1e-12j
        residual[self.miss, 269] = 1e-12
        for a, b in ((0, 200), (200, 268), (268, 361)):
            v = np.zeros(b - a)
            hh_metric.audit("test", root, root, slice(a, b), residual[:, a:b], v, v, f.checkpoint)
        data = load(root / "hh-metric.json")
        self.assertEqual(len(data), 361)
        self.assertEqual([r["angle"] for r in data if r["action"] == "second"], [269])
        self.assertEqual([r["angle"] for r in data if r["action"] == "first"], [256, 268])
        self.assertTrue(all(r["same_one_step"] for r in data))
        self.assertEqual(data[256]["draw_twice-refine"], 2e-12)
        self.assertEqual(data[269]["draw_twice-refine"], 0.0)
        self.assertEqual(data[269]["all_row_max"], 2e-12)

    def test_operator_change(self):
        self.factor.a.research_epoch = 2
        with self.assertRaises(AssertionError):
            self.capture()

    def test_mismatched_live_rows(self):
        self.factor.a.sample_rows = self.factor.a.sample_rows[::-1]
        with self.assertRaises(AssertionError):
            self.capture()

    def test_different_vector(self):
        self.x[7, 13] += 1.0e-9
        with self.assertRaises(AssertionError):
            self.capture()


if __name__ == "__main__":
    unittest.main(verbosity=2)
