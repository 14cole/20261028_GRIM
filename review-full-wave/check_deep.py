"""Verify the published reproduction, saved observations and counterexamples."""

from deep_report import read, root
from PIL import Image
import numpy as np
from collections import defaultdict
import csv


def cut(body, tag):
    return np.array(
        [
            float(r["test_dBsm"])
            for r in read("probe_cuts")
            if r["body"] == body and r["GHz"] == "1.5" and r["run"] == tag
        ]
    )


with open("data/B2sphere.csv") as original:
    before = np.array(
        [
            float(r["test_dBsm"])
            for r in csv.DictReader(original)
            if r["body"] == "sphere6" and r["run"] == "(0.01+188.365156834j)"
        ]
    )
assert before.shape == (362,)
np.testing.assert_allclose(cut("sphere", "0"), before, atol=1e-6, rtol=0)
r = np.loadtxt(root / "ball72.txt")
assert sum(abs(before - r) > 3) == 226
assert np.max(abs(cut("sphere", "0.01") - r)) < 0.05
for body in ["sphere", "lossless", "prolate", "disk"]:
    for run in ["0", "0.01"]:
        a = [
            x
            for x in read("probe_cuts")
            if x["body"] == body and x["GHz"] == "1.5" and x["run"] == run
        ]
        assert len(a) == 362
        misses = sum(int(x["miss"]) for x in a)
        print(
            body,
            run,
            misses,
            "misses, worst dB",
            max(abs(float(x["diff_dB"])) for x in a),
        )
        if run == "0.01":
            assert (misses > 0) == (body == "disk")
        elif body == "sphere":
            assert misses == 226
for name in ["probe_cuts", "coverage", "control", "cuts", "loss", "neutral", "fixed"]:
    groups = defaultdict(set)
    for r in read(name):
        key = r["body"], r["GHz"], r["run"]
        look = r["az_deg"], r["el_deg"], r["pol"]
        assert look not in groups[key]
        groups[key].add(look)
        d = float(r["test_dBsm"]) - float(r["ref_dBsm"])
        assert abs(d - float(r["diff_dB"])) < 2e-8
        assert int(r["miss"]) == (abs(d) > 3)
    assert groups and all(len(v) == 362 for v in groups.values())
for p in root.glob("*.png"):
    with Image.open(p) as im:
        im.verify()
for m in [5, 6, 7, 8]:
    values = [
        float(r["imag_ohm"])
        for r in read("poles")
        if int(r["m"]) == m
        and r["quadrature"] == "0"
        and float(r["relative_pencil_residual"]) < 1e-8
    ]
    assert len(values) == 11
    print("TE5 cluster mean (ohms)", m, np.mean(values))
