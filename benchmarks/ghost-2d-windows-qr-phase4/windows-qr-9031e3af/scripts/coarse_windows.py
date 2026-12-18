"""Follow up on failures exposed by lowering the P3 contour count.

Run --select after the all-angle tables and before the separate dual probes.
Only solver test inputs use the alternate geometry source.
"""

import argparse
import importlib.util
import sys
from collections import defaultdict

from config import RAW, ROOT, dump, norm_sha, read
from design import task
from reduce_case import plan
from tables import read_table

SELECTION = ROOT / "coarse-probes.json"
BOUNDARY = ROOT / "boundary-probes.json"


def fixture():
    # The diagnostic process is independent. Preserve its original worker,
    # and import only the same case definitions used by the full test.
    source = RAW / "ladder"
    fn = source / "scripts" / "cases.py"
    assert norm_sha(fn) == read(source / "frozen.json")["cases.py"]
    assert "cases" not in sys.modules
    item = importlib.util.spec_from_file_location("cases", fn)
    mod = importlib.util.module_from_spec(item)
    sys.modules["cases"] = mod
    item.loader.exec_module(mod)


def candidates(boundary=False):
    table = {r["run"]: r for r in read_table("runs")}
    found = defaultdict(list)
    for trial in read_table("witnesses"):
        key = trial["reference"][:-3]
        run = table[trial["run"]]
        if run["block"] not in (("41-boundary",) if boundary else ("33-coarsen", "39-fine")):
            continue
        if not (trial["control"] and trial["pol"] == "HH" and trial["metric"] == "field"):
            continue
        # Probe at most five selected directions per observation. Include the
        # largest qualifying discrepancy, then prefer the clearest sign change.
        info = defaultdict(dict)
        for r in read_table("columns/" + trial["reference"]):
            if r["pol"] == "HH":
                info[r["run"]][int(r["angle"])] = float(r["field"])
        a = info[trial["control"]]
        b = info[trial["run"]]
        angles = [k for k, y in b.items() if y > 1e-10 >= a[k]]
        assert len(angles) == int(trial["affected"])
        top = int(float(trial["peak_angle"]))
        selected = sorted(angles, key=lambda k: (k != top, a[k] - b[k], k))[:5]
        found[key].append([trial["variant"][0], sorted(selected)])
    if not boundary:
        assert found["coatHighN56P3"] == [["w", [68, 69, 221, 222, 268]]]
    keyed = {
        k + "-" + mode: [mode, angles]
        for k, pairs in sorted(found.items())
        for mode, angles in sorted(pairs)
    }
    assert len(keyed) == sum(map(len, found.values()))
    return keyed


def choose(boundary=False):
    data = read(BOUNDARY if boundary else SELECTION)
    groups = defaultdict(list)
    for r in read_table("tests/window_screen"):
        if r["key"] in data and r["state"] == "screened":
            groups[r["key"]].append(r)
    trials = []
    for search_id, rows in sorted(groups.items()):
        key = search_id.rsplit("-", 1)[0]
        job = read(RAW / (key + "-lu") / "done.json")["job"]
        kind = data[search_id][0]

        # Only generate prospective confirmations. An unfavorable prediction
        # stays visible. The acceptance decision comes from independent LU.
        def rank(v):
            return float(v["estimate_local"]), float(v["estimate"]), int(v["start"]), int(v["width"])

        selected = [min(rows, key=rank)]
        if key in ("coatHighN56P3", "again56t1"):
            for n in data[search_id][1]:
                x = [r for r in rows if int(r["angle"]) == n]
                if x:
                    selected.append(min(x, key=rank))
        seen = set()
        for r in selected:
            start, width = int(r["start"]), int(r["width"])
            if (start, width) in seen:
                continue
            seen.add((start, width))
            tag = f"search{key}{kind}a{start}w{width}"
            case = task(
                tag,
                job["case"],
                threads=job["threads"],
                degree=3,
                width=width,
                order=f"start{start}x32",
            )
            trials.append((case, [kind + "-auto", kind + "-qr"], key))
            print(key, start, width, r["angle"], format(float(r["estimate_local"]), ".6g"))
    assert trials
    print("Screen confirmations", len(plan("boundaryWindows" if boundary else "coarseWindows", trials)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--select", action="store_true")
    parser.add_argument("--boundary", action="store_true")
    args = parser.parse_args()
    if args.select:
        selection = candidates(args.boundary)
        dest = BOUNDARY if args.boundary else SELECTION
        if dest.exists():
            assert read(dest) == selection
        else:
            dump(dest, selection)
        print(len(selection), "additional HH field cases")
    else:
        choose(args.boundary)
