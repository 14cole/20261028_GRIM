"""Consistency checks for the B2 exterior experiments and the cached controls."""

from collections import defaultdict

import numpy as np

from exterior_modes import data
from exterior_poles import center, width
from exterior_report import ghost
from traces import Z0, db, eta, mie, wave


def main():
    cases = defaultdict(list)
    for row in data("cuts"):
        cases[row["body"], row["run"]].append(row)
    for key, rows in cases.items():
        assert [(int(r["az_deg"]), int(r["el_deg"]), r["pol"]) for r in rows] == [
            (a, 0, p) for a in range(181) for p in ("HH", "VV")
        ], key
        x = np.array(
            [
                [
                    float(r[field])
                    for field in [
                        "test_dBsm",
                        "ref_dBsm",
                        "diff_dB",
                        "below_peak_dB",
                        "miss",
                    ]
                ]
                for r in rows
            ]
        )
        assert np.isfinite(x).all()
        assert np.max(abs(x[:, 0] - x[:, 1] - x[:, 2])) < 2.0e-8
        assert np.max(abs(x[:, 1] + x[:, 3] - max(x[:, 1]))) < 2.0e-8
        assert np.array_equal(abs(x[:, 2]) > 3, x[:, 4])
    for label in ["disk", "lower", "upper", "denser"]:
        assert not any(int(r["miss"]) for r in cases["Disk", label])
    assert sum(int(r["miss"]) for r in cases["Disk", "RWG 0.12"]) == 206
    assert sum(int(r["miss"]) for r in cases["Sphere Mie", "RWG"]) == 362
    for label in ["rings", "3D"]:
        assert (
            max(abs(float(r["diff_dB"])) for r in cases["Sphere Mie", label]) < 1.0e-5
        )
    assert max(abs(float(r["diff_dB"])) for r in data("band")) < 1.0e-6
    assert len(data("band")) == 19 * 362 and len(data("refinement")) == 3 * 362
    assert (
        max(abs(float(r["refined_minus_default_dB"])) for r in data("refinement")) < 0.5
    )
    assert len(data("poles")) == 39
    assert (
        min(
            float(r["sampled_H6_fraction"])
            for r in data("poles")
            if r["sampled_H6_fraction"]
        )
        > 0.999
    )
    _, low, high = width()
    assert 0.75 < high - low < 0.76
    test = ghost("peak384")
    assert (
        max(
            abs(
                test
                - db(mie(0.44 * center / 1500, Z0 / eta) * (wave * 1500 / center) ** 2)
            )
        )
        < 0.06
    )
    for name, case in [("rwg_modes", "0.12"), ("ring_modes", "disk")]:
        for pol in ("HH", "VV"):
            rows = [r for r in data(name) if r["case"] == case and r["pol"] == pol]
            a = sum(complex(float(r["real"]), float(r["imag"])) for r in rows)
            assert (
                abs(db(4 * np.pi * abs(a * wave) ** 2) - float(rows[0]["total_dBsm"]))
                < 1.0e-5
            )
    print(
        "Verified",
        len(cases),
        "cuts, all 19 Mie frequencies, sensitivity, modes and pole checks.",
    )


if __name__ == "__main__":
    main()
