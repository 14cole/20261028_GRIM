"""Offline replay checks for the real validation draws. Standard library only."""

import hashlib
import json
from collections import defaultdict

from tables import OUT, read_table
from verify import ROOT, audit, close, pair_checks, read, unique

FOLDER = OUT / "replay"


def check_replay(complete=True, linked=True):
    root = FOLDER
    runs, stats = audit(root)
    plans = ROOT / "plans" / "replay"
    keys = ["observed"] + (["conditional"] if complete else [])
    if complete or any(k.startswith("L") for k in runs):
        keys.extend(("late", "more"))
    entries = [j for item in keys for j in read(plans / (item + ".json"))]
    assert len(entries) == len(runs)
    controls = {v["label"]: v for v in entries}
    assert set(runs) == set(controls)
    driver = (ROOT / "scripts" / "seed_sampling.py").read_bytes().replace(b"\r\n", b"\n")
    manifests = unique("digests", "run", root)
    stages = unique("factors", "run pol", root)
    sections = defaultdict(list)
    for b in read_table("batches", root):
        sections[b["run"]].append(b)
    asm = defaultdict(list)
    for a in read_table("assemblies", root):
        asm[a["run"]].append(a)
    draws = defaultdict(list)
    for r in read_table("draws", root):
        sample = draws[r["run"], int(r["event"])]
        assert len(sample) == int(r["position"])
        sample.append(int(r["row"]))
    trace = defaultdict(list)
    for t in read_table("traces", root):
        series = trace[t["run"]]
        assert len(series) == int(t["index"])
        assert int(t["local"]) in range(int(t["width"]))
        close(float(t["maximum"]), max(float(t["p_peak"]), float(t["scaled_peak"])))
        close(float(t["maximum"]), max(float(t["p"]), float(t["scaled"])))
        if t["limit"]:
            assert t["would_rebuild"] == str(float(t["maximum"]) > float(t["limit"]))
        else:
            assert t["role"] == "reconstruction_errors" and t["would_rebuild"] == "False"
        series.append(t)
    results = unique("timed_fields", "run", root) if complete else {}
    matched = 0
    for label, x in runs.items():
        j = controls[label]
        assert x["profile"] == j["profile"] and x["variant"] == j["variant"]
        assert x["angles"] == "361" and x["quality_gate"] == "True"
        assert x["case"] == "coatSkew" and x["degree"] == "3" and x["dofs"] == "4500"
        if j["profile"] == "lu":
            assert label not in trace
            continue
        g = manifests[label,]
        assert g["driver"] == hashlib.sha256(driver).hexdigest()
        assert x["draw"] == j["draw"] == g["draw"]
        seeds = json.loads(g["seeds"])
        assert len(seeds) == 1 + int(x["rebuilt"]) and seeds[0] == int(x["initial"])
        assert all(0 <= s < 2**63 for s in seeds)
        assert x["backend"] == "cpu_hmatrix"
        final = [stages[label, p] for p in ("VV", "HH")]
        assert {int(f["validation_seed"]) for f in final} == set(seeds)
        assert all(
            f["extended_cluster_limit"] == "1024" and float(f["exact_sample_row_limit"]) == 1e-12
            for f in final
        )
        if j["profile"] == "plain":
            source = j["capture"]
            assert x["same_field"] == "True" and x["field"] == runs[source]["field"]
            assert runs[source]["initial"] == x["initial"]
            item = results[label,]
            assert item["same_field"] == "True" and float(item["delta"]) == 0
            for pol in ("VV", "HH"):
                rec = stats[source, pol]
                close(float(item[pol + "_peak"]), rec["field"])
                assert int(item[pol + "_missed"]) == int(rec["field_miss"])
            matched += 1
            continue
        parts = sections[label]
        n = (361 + j["width"] - 1) // j["width"]
        assert len(parts) == 2 * n and sum(int(a["count"]) for a in parts) == 722
        assert [a["pol"] for a in parts] == ["VV"] * n + ["HH"] * n
        assert int(x["traced_coefficients"]) == sum(int(a["coefficients"]) for a in asm[label])
        assert int(x["traced_queries"]) == sum(int(a["queries"]) for a in asm[label])
        assert [int(a["seed"]) for a in asm[label]] == seeds
        for ix, a in enumerate(asm[label]):
            sr = draws[label, ix]
            assert len(sr) == len(set(sr)) == 64 and all(0 <= i < 4500 for i in sr)
            assert str(2842 in sr) == a["contains"]
            if ix == 0:
                assert a["count"] == "2" and (2842 in sr) == (j["draw"] == "include")
            else:
                assert a["count"] == "1"
        assert trace[label]
        assert sum(t["would_rebuild"] == "True" for t in trace[label]) == int(x["rebuilt"])
        for t in trace[label]:
            assembly = seeds.index(int(t["seed"]))
            assert int(t["responsible"]) in draws[label, assembly]
            assert float(t["operator"]) == float(asm[label][assembly]["tolerance"])
        for i, p in enumerate(("VV", "HH")):
            group = parts[n * i : n * (i + 1)]
            assert float(group[-1]["after"]) == float(final[i]["tolerance"])
            for a, b in zip(group, group[1:]):
                assert float(a["after"]) == float(b["before"])
            for b in group:
                if int(b["reused_basis_batches"]) and b["before"] != b["after"]:
                    assert int(b["fallback_batches"]) >= 1
        if j["variant"] == "w-idle":
            ordinary = label.removesuffix("idle") + "auto"
            assert all(x[k] == runs[ordinary][k] for k in ("field", "hash_b", "hash_x"))
    if linked:
        original = {r["run"]: r for r in read_table("runs")}
        for t in read_table("sources", root):
            base = original[t["natural"]]
            candidate = runs[t["run"]]
            assert t["field_match"] == str(base["field"] == candidate["field"])
            if base["profile"] == "capture":
                assert t["coefficient_match"] == str(base["hash_x"] == candidate["hash_x"])
            assert base["snapshot"] == candidate["snapshot"]
            if t["sample_match"] == "True":
                assert t["field_match"] == "True"
    if complete:
        pair_checks(root, runs)
    print("Recorded draws checked", len(trace), "captures and", matched, "matched field outputs.")


if __name__ == "__main__":
    import argparse

    if not __debug__:
        raise SystemExit("Enable assertions")
    cli = argparse.ArgumentParser()
    cli.add_argument("--preliminary", action="store_true")
    flag = cli.parse_args().preliminary
    check_replay(complete=(FOLDER / "pairs.csv").exists(), linked=not flag)
