# Offline evidence check

This portable command checks the report's numeric basis without importing GHOST, accessing the network, or starting an experiment. It uses only the Python standard library. Review the code below and save it as `verify.py` outside a clean copy of this evidence, preserving the source exactly. From the evidence root, run `python -I -B ../verify.py` if you saved the file one directory above it. Use an existing CPython 3.10 or newer and keep assertions enabled.

The checker verifies the package manifest, chronology, process records, both input counts, native path labels, paired and light hashes, dense batch coverage and within-pair changes. It recomputes the timing and memory summaries directly from the individual rows. The [reproduction guide](REPRODUCE.md) specifies the additional data needed for an independent numerical run. A check of the published summaries does not repeat the dense matrix products or independently verify private captures.

~~~python
from hashlib import sha256
from pathlib import Path
from statistics import median
import csv
import json
import math
import re

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
root = Path.cwd()
def digest(blob):
    return sha256(blob).hexdigest()

def read(name):
    with (root / "data" / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def same(a, b):
    assert math.isclose(float(a), float(b), rel_tol=1e-11, abs_tol=1e-10), (a, b)

manifest = set()
for line in (root / "SHA256SUMS").read_text(encoding="ascii").splitlines():
    expected, name = line.split("  ", 1)
    assert re.fullmatch(r"(?:data/)?[\w.-]+", name) and name not in manifest
    file = root / name
    assert file.is_file() and file.resolve().is_relative_to(root)
    assert digest(file.read_bytes()) == expected, name
    manifest.add(name)
assert manifest == {"README.md", "NOTES.md", "REPRODUCE.md", "VERIFY.md"} | {
    f.relative_to(root).as_posix() for f in (root / "data").iterdir() if f.is_file()
}
meta = json.loads((root / "data/environment.json").read_bytes())
assert meta["main"] == "9031e3af37857db4cd78c330b57722d0f03885a4"
assert meta["kit"] == "9f84c262075accdf78937785053ebffbbb1bf9a8"
runs, jobs, seals = read("runs"), read("processes"), read("seals")
ch, batches, fields = read("channels"), read("batch_audit"), read("field_audit")
pairs, summary = read("pairs"), read("summary")
assert [len(x) for x in (runs, jobs, seals, ch, batches, fields, pairs, summary)] == [
    44, 49, 49, 88, 96, 48, 96, 32
]
index = {r["sequence"]: r for r in runs}
assert len(index) == 44 and sum(r["case"] == "check" for r in jobs) == 5
last_seal = last_exit = ""
for n, (j, s) in enumerate(zip(jobs, seals), 1):
    assert j["sequence"] == s["sequence"] == str(n)
    assert s["prior_seal"] == last_seal
    last_seal = s["seal_sha256"]
    assert last_exit < j["created_utc"] < j["exited_utc"]
    last_exit = j["exited_utc"]
    assert j["exit_code"] == j["active_before_close"] == "0"
    assert j["forced"] == j["timeout"] == "False"
    assert min(int(j["min_free_mib"]), int(j["min_commit_headroom_mib"])) >= 512
    assert float(j["tree_observed_private_mib"]) <= float(j["cap_gib"]) * 1024
    if j["case"] == "check":
        continue
    r = index[str(n)]
    assert all(j[k] == r[k] for k in ("case", "threads", "arm", "round", "process_s", "cpu_s"))
    assert r["rhs_request_columns"] == "722" and r["quality"] == "True"
    assert r["openblas_pools"] == r["threads"] + "/" + r["threads"]
    assert r["native"] == "ghost_far.dll|ghost_table.dll"
    assert r["sweep_fallback_batches"] == r["sweep_fallback_columns"] == "0"
    share = r["case"] != "loose" and r["arm"] in ("paired", "light")
    assert (int(r["shared_entries"]) > 0) == share
    expected = "2" if share and r["arm"] == "light" else "0"
    assert r["deferred"] == r["restored"] == expected
    pol = [c for c in ch if c["sequence"] == str(n)]
    assert [c["polarization"] for c in pol] == ["VV", "HH"]
    assert all(c["input_columns"] == "361" for c in pol)
    assert sum(int(c["factor_columns"]) for c in pol) == int(r["rhs_factor_columns"])
    if r["arm"] != "dense":
        assert r["backend"] == "cpu_hmatrix"
        assert all(c["shared_targets"] == ("2" if share else "1") for c in pol)
        assert all(float(c["sampled_backward_max"]) <= 1e-12 for c in pol)
    else:
        assert r["backend"] == "cpu"
assert last_seal == meta["last_seal_sha256"]
assert jobs[0]["post_check"] == "corrected_column_accounting"
assert index["1"]["rhs_factor_columns"] == "564"

def identity(row):
    return row["threads"], row["case"], row["arm"]

small = [r for r in runs if r["case"] != "cards" and r["arm"] != "dense"]
assert len({identity(r) for r in small}) == 24
for r in small:
    b = [a for a in batches if identity(a) == identity(r)]
    f = [a for a in fields if identity(a) == identity(r)]
    assert [x["polarization"] for x in b] == ["VV", "VV", "HH", "HH"]
    assert [int(x["columns"]) for x in b] == [256, 105, 256, 105]
    assert [x["polarization"] for x in f] == ["VV", "HH"]
    for a in b:
        assert int(a["to_deg"]) - int(a["from_deg"]) + 1 == int(a["columns"])
        for metric, limit in [("physical", 1e-12), ("equilibrated", 1e-12), ("field", 1e-10)]:
            assert 0 <= float(a[metric]) <= limit and a[metric + "_failures"] == "0"
            assert int(a["from_deg"]) <= int(a[metric + "_deg"]) <= int(a["to_deg"])
    for z in f:
        values = [float(a["field"]) for a in b if a["polarization"] == z["polarization"]]
        assert float(z["normalized_field_max"]) == max(values)
    if r["arm"] == "light" or r["case"] == "loose":
        partner = next(a for a in small if a["threads"] == r["threads"]
                       and a["case"] == r["case"] and a["arm"] == "paired")
        assert all(r[k] == partner[k] for k in ("mesh_sha256", "field_sha256", "operator_signature"))
        prior = [a for a in batches if identity(a) == identity(partner)]
        assert all(a["x_sha256"] == v["x_sha256"] for a, v in zip(b, prior))
assert sum(int(x["columns"]) for x in batches) == 17328
assert sum(int(x["columns"]) * int(x["unknowns"]) for x in batches) == 28378932

cards = [r for r in runs if r["case"] == "cards"]
assert len(cards) == 12 and len({r["field_sha256"] for r in cards}) == 1
for budget in ("1", "4"):
    fixed = [r for r in cards if r["threads"] == budget]
    assert [r["arm"] for r in fixed] == ["paired","light","light","paired","paired","light"]
    for k in ("scene_sha256", "operator_signature", "condition_est", "rhs_factor_columns",
              "shared_calls", "shared_entries", "operator_total_bytes", "inverse_total_bytes"):
        assert len({r[k] for r in fixed}) == 1
    for label in ("VV", "HH"):
        rows = [c for c in ch if c["case"] == "cards" and c["threads"] == budget
                and c["polarization"] == label]
        assert len(rows) == 6
        for tag in ("operator_record_sha256", "inverse_method_sha256", "inverse_rank",
                    "operator_max_rank", "condition_est", "input_columns", "factor_columns"):
            assert len({r[tag] for r in rows}) == 1
    for item in (s for s in summary if s["threads"] == budget):
        key = item["metric"]
        records = [v for v in pairs if v["threads"] == budget and v["metric"] == key]
        assert [r["order"] for r in records] == ["P-L", "L-P", "P-L"]
        diffs, pct = [], []
        for v in records:
            a, b = index[v["paired_seq"]], index[v["light_seq"]]
            assert a["arm"] == "paired" and b["arm"] == "light"
            assert a["round"] == b["round"] == v["round"]
            assert a["threads"] == b["threads"] == budget
            x, y = float(a[key]), float(b[key])
            same(v["paired"], x)
            same(v["light"], y)
            same(v["light_minus_paired"], y - x)
            diffs.append(y - x)
            if x:
                pct.append(100 * (y / x - 1))
                same(v["delta_percent"], pct[-1])
            else:
                assert not v["delta_percent"]
        same(item["median_delta"], median(diffs))
        assert int(item["decreases"]) == sum(d < 0 for d in diffs)
        if pct:
            same(item["median_pct"], median(pct))
            same(item["min_pct"], min(pct))
            same(item["max_pct"], max(pct))
        if key in ("ws_mib", "commit_mib", "solver_s", "process_s"):
            print(budget, key, round(median(diffs), 5), round(median(pct), 5))
print("Verified 44 measurements, 17,328 dense comparisons, and six matched pairs.")
~~~
