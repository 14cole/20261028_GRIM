"""Verify all azimuth cuts, material and geometry conventions, and solver controls."""

import csv
from collections import defaultdict

import numpy as np

from coupled import path, z
from trial3d import geometry, runs


def rows(name):
    with open(path / (name + ".csv")) as file:
        return list(csv.DictReader(file))


def main():
    assert z.imag == 0.5 and abs(z.real * 376.730313668 - 0.01) < 1e-14
    report = rows("summary")
    for table, cols in [
        ("ghost_cuts", ("test_dBsm", "ref_dBsm", "diff_dB", "below_peak_dB", "miss")),
        (
            "fin_pairs",
            (
                "first_dBsm",
                "second_dBsm",
                "first_minus_second_dB",
                "below_second_peak_dB",
                "over_3dB",
            ),
        ),
    ]:
        series = defaultdict(list)
        for row in rows(table):
            series[row.get("pair", row.get("run"))].append(row)
            if table == "fin_pairs":
                assert row["independent_truth"] == "unavailable"
        for label, cut in series.items():
            assert [(int(r["az_deg"]), int(r["el_deg"]), r["pol"]) for r in cut] == [
                (a, 0, p) for a in range(181) for p in ("HH", "VV")
            ]
            y, r, d, h, m = np.array([[float(row[k]) for k in cols] for row in cut]).T
            assert np.all(np.isfinite(y + r + d + h))
            assert np.max(abs(y - r - d)) < 2e-8
            assert np.max(abs(r.max() - r - h)) < 2e-8
            assert np.array_equal(m, abs(d) > 3)
            summary = next(s for s in report if s["run_or_pair"] == label)
            assert int(summary["over_3dB"]) == m.sum()
            assert int(summary["weak_over_3dB"]) == m[h > 20].sum()
            assert abs(abs(float(summary["diff_dB"])) - max(abs(d))) < 2.0e-7
    assert len(report) == 16
    for case in runs:
        t, w, s = geometry(case)
        n = np.cross(t[:, 3:6], t[:, 6:])
        assert np.allclose(np.linalg.norm(n, axis=1), 1) and w.min() > 0
        size = next(r for r in rows("timing") if r["case"] == case)
        assert int(size["rows"]) == 2 * len(t)
        assert int(size["columns"]) == 2 * int(
            np.sum(1 + s[:, 11] * (1 + (s[:, 10] < 2).astype(int)))
        )
        # Every pair of frames spans a plane. Circular sources are independently tilted.
        axes = np.cross(s[:, 3:6], s[:, 6:9])
        assert np.allclose(np.linalg.norm(axes, axis=1), 1)
        assert np.linalg.matrix_rank(axes[s[:, 10] < 2]) == 3
    assert {r["case"] for r in rows("boundary")} == set(runs)
    assert max(float(r["max_far_reeval_dB"]) for r in rows("boundary")) < 1e-3
    assert np.max(np.loadtxt(path / "rwg_check.txt")[:, -1]) < 1.0e-7
    print(
        "Verified per-look differences, counts, geometry, fixed impedance, far fields and full-matrix RWG comparison."
    )


if __name__ == "__main__":
    main()
