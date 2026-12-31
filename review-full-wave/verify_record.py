"""Verify the pinned merges and recompute the key counts in RECORD.md from stored data."""

import csv
import itertools
import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FIRST = "bc94ff54840a872f344c4b451b380e0f2401df7d"
METAL = "449e1aa68cbc3885ab0ea7529c929de105dffce2"
COATED = "9f3ea0a0147df0587cea2e44eb8eae80a0510d09"
MERGES = {
    "UPD-274": (METAL, "6dc9b0ef01bca2ac923be2e28d2228c29050eba9"),
    "UPD-275": (COATED, "27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29"),
}


def read(name):
    with (DATA / name).open(newline="") as f:
        yield from csv.DictReader(f)


def tree(rev):
    git = ["git", "-C", str(ROOT)]
    if subprocess.run(
        [*git, "cat-file", "-e", rev + "^{commit}"],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
        stderr=subprocess.DEVNULL,
        check=False,
    ).returncode:
        subprocess.run(
            [
                *git,
                "fetch",
                "--no-tags",
                "--depth=1",
                "--filter=blob:none",
                "origin",
                rev,
            ],
            check=True,
        )
    return subprocess.check_output(
        [*git, "rev-parse", rev + "^{tree}"], text=True
    ).strip()


def angle(r):
    return int(r["MHz"]), int(r["az_deg"]), int(r["el_deg"]), r["pol"]


def accuracy():
    grid = set(itertools.product(range(1000, 2001, 25), range(181), [0], ["HH", "VV"]))
    cuts = {"sphere": {}, "disk": {}}
    for r in read("dielectric/looks.csv"):
        if r["run"] != "build":
            continue
        case = cuts[r["body"]]
        assert angle(r) not in case
        diff = float(r["test_dBsm"]) - float(r["reference_dBsm"])
        assert abs(diff - float(r["signed_dB"])) < 2e-8
        case[angle(r)] = (diff, float(r["below_peak_dB"]), float(r["ref_change_dB"]))
    for name, case in cuts.items():
        assert case.keys() == grid
        misses = [k for k, (d, _, _) in case.items() if abs(d) > 3]
        weak = [k for k in misses if case[k][1] > 20]
        worst = max(case, key=lambda k: abs(case[k][0]))
        print(
            name,
            len(case),
            "misses",
            len(misses),
            "weak misses",
            len(weak),
            "worst",
            worst,
            case[worst],
        )
        assert len(misses) == len(weak) == {"sphere": 0, "disk": 55}[name]
    plans = defaultdict(dict)
    for r in read("regression/looks.csv"):
        if r["plan"] in ("extended", "local", "alone"):
            group = plans[angle(r)]
            assert r["plan"] not in group
            group[r["plan"]] = (float(r["test_dBsm"]), float(r["GHOST_dBsm"]))
    assert len(plans) == 7602 and all(len(g) == 3 for g in plans.values())
    agree = wrong = 0
    for group in plans.values():
        levels = [t for t, _ in group.values()]
        if max(levels) - min(levels) <= 2:
            agree += 1
            wrong += all(abs(t - ref) > 3 for t, ref in group.values())
    print("Three lists agreed", agree, "all three missed", wrong)
    assert (agree, wrong) == (7594, 66)


def desktop():
    for label, rev in [("first", FIRST), ("current", COATED)]:
        log = json.loads((DATA / "window" / label / "results.json").read_text())
        assert log["sha"] == rev and len(log["runs"]) == 4
        assert all(r["changes"][-1][1:] == ["Done", 100] for r in log["runs"])
        assert log["events"] == ["Running / Waiting", "Canceling…", "Running", "Done"]
        assert log["canceled_file_absent"] and len(log["cuts"]) == 2
        assert log["assembly"] == ["queued.grim", "rocket.stl", "inches"]
        print(
            label,
            "4 completed, queued job running after cancel in",
            log["to_next_s"],
            "s",
        )
    rows = list(read("D3.csv"))
    assert len(rows) == 18
    expected = set(
        itertools.product(
            [(FIRST, "0"), (COATED, "0"), (COATED, "1")],
            ["Linux", "Wine"],
            ["host", "Nehalem", "SandyBridge"],
        )
    )
    for r in rows:
        expected.remove(((r["build"], r["coated"]), r["runner"], r["cpu"]))
        assert r["rebuild_identical"] == "True"
        if r["cpu"] != "host":
            assert r["AVX2"] == "0" and int(r["AVX"]) == int(r["cpu"] == "SandyBridge")
        assert all(
            float(r[a + "_max_error_over_peak"]) < 1e-5
            for a in ("matrix", "rhs", "waves")
        )
    assert not expected
    print("18 portability checks, 12 without AVX2")


def timing():
    rows = list(read("window/priority.csv"))
    pairs = {(r["body"], r["pair"], r["order"]): r for r in rows}
    assert len(pairs) == len(rows) == 16
    for body in ("sphere", "canards", "straight", "rocket"):
        for pair in ("1", "2"):
            a, b = (pairs[body, pair, arm] for arm in ("shipped", "on_demand"))
            assert a["PO_trials_before"] == "4" and b["PO_trials_before"] == "0"
            assert a["PO_trials_after"] == b["PO_trials_after"] == "4"
            for k in ("GHz", "faces", "planned_bytes"):
                assert a[k] == b[k]
            old, new = float(a["full_wave_ready_s"]), float(b["full_wave_ready_s"])
            print(
                body,
                pair,
                f"estimate {old:.3f} -> {new:.3f} s, saved {old - new:.3f} s, later PO {float(b['later_PO_s']):.3f} s",
            )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization to enable the checks.")
    for upd, (source, merged) in MERGES.items():
        a, b = tree(source), tree(merged)
        assert a == b, (upd, a, b)
        print(upd, "same tree", a)
    accuracy()
    desktop()
    timing()
