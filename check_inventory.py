"""Offline inventory of published result tables. Does not import or run the solver."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import subprocess

HERE = Path(__file__).resolve().parent
STUDY = HERE / "benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd"
MAIN = "9031e3af37857db4cd78c330b57722d0f03885a4"
SCHEDULER = "8c343ea738e8a641ecd64e946611808c2e3b58e6"
SOURCE = "3db3a91064e6b43c9718f8504f25b54b462a2c75"
FILE = "benchmarks/ghost-2d-recovery-scheduling-9031e3af/windows-results.json"
SHA256 = "07cecc479cc820e7124f1658f9741108bf65c2495feaf882f42b90db31fefe2e"


def read(path):
    return json.loads(path.read_bytes())


def native():
    pins = read(STUDY / "results/pins.json")
    assert pins["base"] == MAIN
    assert pins["review_commit"] == "97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12"
    assert pins["previous_evidence"] == "8124e8c999a16dcb70fcfab50e171e84a5d6abce"
    assert (
        pins["patch"]
        == hashlib.sha256(
            (STUDY / "01-qr-correction-recovery.patch").read_bytes()
        ).hexdigest()
    )
    worker = (STUDY / "scripts/worker.py").read_bytes()
    assert hashlib.sha256(worker).hexdigest() == pins["worker"]["scripts/worker.py"]
    assert b'frequencies_ghz=[j["freq"]]' in worker
    plans = {
        job["label"]: job
        for path in (STUDY / "plans").glob("*.json")
        for job in read(path)
    }
    with (STUDY / "results/runs.csv").open(encoding="utf8", newline="") as f:
        runs = list(csv.DictReader(f))
    groups = defaultdict(list)
    for row in runs:
        if row["profile"] == "plain":
            groups[row["process"]].append(row)
    dispatch = Counter()
    band = Counter()
    widths = Counter()
    for key, items in groups.items():
        task = plans[key]
        assert task["arm"] in ("B", "Q", "R")
        assert task["profile"] == "plain"
        specs = task.get("steps", [task])
        assert len(items) == len(specs)
        actual = {r["run"]: r for r in items}
        for step in specs:
            name = key + "/" + step["label"] if "steps" in task else key
            r = actual[name]
            assert float(r["freq"]) == step["freq"] and r["arm"] == task["arm"]
            opts = json.loads(r["actual_settings"])
            assert opts["factorization"] == "compressed"
            assert opts["ram_budget_gib"] is None
            dispatch[r["backend"]] += 1
            if "steps" in task:
                assert r["backend"] == "cpu_hmatrix"
                assert int(r["count"]) == 361
                assert int(r["width"]) == 256
                assert r["rhs"] == "auto" and r["degree"] == "1"
                band[r["arm"]] += 1
        if "steps" in task:
            assert task["case"] == "airfoil"
            assert [s["freq"] for s in specs] == list(range(1, 11))
        widths[str(len(specs))] += 1
    assert widths == {"1": 702, "10": 72}
    assert dispatch == {"cpu_hmatrix": 1224, "cpu_compressed": 198}
    assert band == {"B": 240, "Q": 240, "R": 240}
    return {
        "baseline": pins["base"],
        "earlier_evidence": pins["previous_evidence"],
        "earlier_patch_sha256": pins["phase4_patch"],
        "candidate_evidence": pins["review_commit"],
        "candidate_patch_sha256": pins["patch"],
        "clean_processes_by_calls": dict(widths),
        "clean_calls_per_backend": dict(dispatch),
        "airfoil_calls_by_arm": dict(band),
        "dense_audit_runs": sum(r["profile"] == "lu" for r in runs),
        "matched_PR79_native_pairs": 0,
    }


def hosted(data):
    assert hashlib.sha256(data).hexdigest() == SHA256, "Use the original Git blob bytes"
    cases = []
    columns = wins = changed = 0
    for case in json.loads(data):
        runs = case["runs"]
        assert len(runs) == 6 and case["cpus"] == [4, 2]
        ref = case["reference"]
        assert ref["method"] == "reference"
        assert ref["frequencies"] == case["frequencies"]
        assert case["columns"] == len(ref["frequencies"]) * 361 * 2
        assert all(unit[2] == "cpu" for unit in ref["units"])
        assert case["deep"] == 0
        arms = {}
        for method in ("baseline", "candidate"):
            group = [r for r in runs if r["method"] == method]
            assert sorted(r["pair"] for r in group) == [0, 1, 2]
            for r in group:
                assert r["units"] == ref["units"]
                assert r["frequencies"] == case["frequencies"]
                assert r["cap_gib"] == case[method]["cap"]
                assert r["mode"] == r["plan"]["mode"]
                assert r["incomplete"] == 0 and r["below"] == 0
                assert 0 <= r["error"] <= 1e-10
            assert len({r["mode"] for r in group}) == 1
            arms[method] = dict(
                mode=group[0]["mode"],
                median_s=median(r["seconds"] for r in group),
                max_tree_rss_mib=max(r["rss_mib"] for r in group),
                max_tree_private_mib=max(r["private_mib"] for r in group),
                worst_field=max(r["error"] for r in group),
                worst_db=max(r["db"] for r in group),
                worst_degrees=max(r["phase"] for r in group),
            )
            for computed, published in (
                ("median_s", "wall"),
                ("max_tree_rss_mib", "peak"),
                ("max_tree_private_mib", "private"),
                ("worst_field", "error"),
                ("worst_db", "db"),
                ("worst_degrees", "phase"),
            ):
                assert math.isclose(
                    arms[method][computed], case[method][published], rel_tol=1e-12
                )
        assert case["baseline"]["cap"] == case["candidate"]["cap"]
        delta = []
        for pair in range(3):
            times = {r["method"]: r["seconds"] for r in runs if r["pair"] == pair}
            value = 100 * (times["candidate"] / times["baseline"] - 1)
            assert abs(value - case["changes_pct"][pair]) < 1e-10
            delta.append(value)
        b, c = arms["baseline"], arms["candidate"]
        pct = 100 * (c["median_s"] / b["median_s"] - 1)
        assert abs(pct - case["wall_pct"]) < 1e-10
        switch = b["mode"] != c["mode"]
        if switch:
            changed += len(delta)
            wins += sum(x < 0 for x in delta)
        entries = 3 * case["columns"]
        columns += entries
        cases.append(
            dict(
                case=case["case"],
                frequencies_ghz=case["frequencies"],
                reference_unknowns=[unit[0] for unit in ref["units"]],
                mesh_profile=case["mesh"],
                cap_gib=case["baseline"]["cap"],
                columns_per_arm=entries,
                changed_dispatch=switch,
                arms=arms,
                percent_from_medians=pct,
                median_paired_percent=median(delta),
                pair_changes_percent=delta,
                source_artifact_id=case["artifact_id"],
                source_artifact_digest=case["sha256"],
            )
        )
    assert (len(cases), columns, wins, changed) == (5, 43320, 12, 12)
    return dict(
        scheduling_head=SCHEDULER,
        source=SOURCE,
        path=FILE,
        sha256=SHA256,
        candidate_field_comparisons=columns,
        changed_plan_pairs=changed,
        changed_plan_candidate_faster=wins,
        cases=cases,
    )


def main():
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--hosted", type=Path, help="Unmodified windows-results.json")
    src.add_argument(
        "--repo", type=Path, help="Local Git repository containing the hosted evidence"
    )
    args = parser.parse_args()
    expected = read(HERE / "inventory.json")
    assert expected["native"] == native()
    print("Native inventory verified. No matched PR 79 pair in the Windows study.")
    if args.hosted or args.repo:
        blob = (
            args.hosted.read_bytes()
            if args.hosted
            else subprocess.check_output(
                ["git", "-C", str(args.repo), "cat-file", "blob", SOURCE + ":" + FILE]
            )
        )
        assert expected["hosted"] == hosted(blob)
        print(
            "Hosted summaries verified from five fixtures, 15 pairs and 43,320 candidate fields."
        )
    else:
        print("Hosted comparison skipped. Supply --repo or --hosted to check it.")


if __name__ == "__main__":
    main()
