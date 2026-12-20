"""Offline cross-check using the Python standard library and the compact evidence only."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import struct

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
POL = ("VV", "HH")
LIMIT = 1.0e-12
FIELD = 1.0e-10


def table(name):
    p = OUT / (name + ".csv")
    if not p.exists():
        p = OUT / (name + ".csv.gz")
    with (gzip.open if p.suffix == ".gz" else open)(
        p, "rt", encoding="utf-8-sig", newline=""
    ) as fp:
        yield from csv.DictReader(fp)


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def check_sums():
    manifest = ROOT / "SHA256SUMS.txt"
    expected = {}
    for line in manifest.read_text().splitlines():
        s, key = line.split("  ", 1)
        assert key not in expected and (ROOT / key).resolve().is_relative_to(
            ROOT.resolve()
        )
        p = ROOT / key
        with p.open("rb") as f:
            h = sha256()
            for b in iter(lambda: f.read(1024**2), b""):
                h.update(b)
        assert s == h.hexdigest(), key
        expected[key] = s
    actual = {
        p.relative_to(ROOT).as_posix()
        for p in ROOT.rglob("*")
        if p.is_file() and p != manifest and "__pycache__" not in p.parts
    }
    assert actual == set(expected), actual ^ set(expected)
    return len(actual)


def baseline():
    pins = read(OUT / "pins.json")
    for path, digest in pins["worker"].items():
        assert sha256((ROOT / path).read_bytes()).hexdigest() == digest
    assert (
        pins["patch"]
        == "adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c"
    )
    assert pins["review_commit"] == "97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12"
    assert (
        pins["base"] == "9031e3af37857db4cd78c330b57722d0f03885a4"
        and len(pins["files"]) == 15
    )
    verified = 0
    for _, x in read(ROOT / "inputs.json")["cases"].items():
        raw = json.dumps(x["snapshot"], sort_keys=True, separators=(",", ":")).encode()
        assert sha256(raw).hexdigest() == x["sha256"]
        verified += 1
    return verified


def accuracy():
    summary = {(x["run"], x["pol"]): x for x in table("accuracy")}
    refs = defaultdict(set)
    for (run, _), s in summary.items():
        refs[s["lu"]].add(run)
    checked = 0
    lu_count = 0
    counts = defaultdict(Counter)
    for name, runs in refs.items():
        dense = {}
        peaks = defaultdict(float)
        for r in table("dense/" + name):
            p = r["pol"]
            k = (p, int(r["position"]))
            f = complex(float(r["real"]), float(r["imag"]))
            assert (
                k not in dense
                and p in POL
                and all(0 <= float(r[x]) <= LIMIT for x in ("physical", "equilibrated"))
            )
            assert math.isfinite(abs(f))
            dense[k] = (int(r["angle"]), f)
            peaks[p] = max(peaks[p], abs(f))
        assert len(dense) % 2 == 0
        n = len(dense) // 2
        assert all((p, i) in dense for p in POL for i in range(n))
        lu_count += len(dense)
        seen = set()
        errors = defaultdict(Counter)
        failed = defaultdict(set)
        for r in table("columns/" + name):
            key = (r["run"], r["pol"])
            pos = int(r["position"])
            assert (key, pos) not in seen and key[0] in runs
            seen.add((key, pos))
            expected, z = dense[key[1], pos]
            assert expected == int(r["angle"])
            delta = abs(complex(float(r["real"]), float(r["imag"])) - z) / peaks[key[1]]
            assert math.isclose(
                delta, float(r["field"]), rel_tol=2e-14, abs_tol=1.0e-28
            )
            assert (delta > FIELD) == (float(r["field"]) > FIELD)
            any_bad = delta > FIELD
            errors[key]["field"] += int(any_bad)
            if any_bad:
                failed[key, "field"].add(expected)
            backward = False
            for label, ab in (("physical", "p"), ("equilibrated", "e")):
                val = float(r[label])
                div = float(r[ab + "_num"]) / float(r[ab + "_den"])
                assert math.isfinite(val) and val >= 0
                assert math.isclose(val, div, rel_tol=2.0e-12, abs_tol=0) and (
                    val > LIMIT
                ) == (div > LIMIT)
                axis = float(r["retained_" + ab])
                op = float(r["operator_" + ab])
                assert (
                    val <= (axis + op) * (1 + 2.0e-12)
                    and abs(axis - op) <= val + (axis + op) * 2.0e-12
                )
                errors[key][label] += int(val > LIMIT)
                if val > LIMIT:
                    failed[key, label].add(expected)
                backward |= val > LIMIT
            errors[key]["any"] += int(backward or any_bad)
            errors[key]["backward"] += int(backward)
        assert len(seen) == len(runs) * 2 * n
        checked += len(seen)
        for k, group in errors.items():
            row = summary[k]
            assert int(row["columns"]) == n
            for metric in ("physical", "equilibrated", "field"):
                assert expand(row[metric + "_mask"]) == failed[k, metric]
            for label, count in group.items():
                assert int(row[label + "_miss"]) == count, (k, label)
                counts[k[0]][label] += count
            valid = (
                row["diagnostic"] == "False"
                and row["gate"] == row["dense_gate"] == "True"
                and group["any"] == 0
            )
            assert valid == (row["accepted"] == "True")
    records = list(table("combined"))
    assert len(records) == len(counts)
    for v in records:
        tally = counts[v["run"]]
        for m, k in tally.items():
            assert int(v[("numerical" if m == "backward" else m) + "_miss"]) == k
        if v["diagnostic"] == "True":
            assert v["accepted"] == "False"
    return dict(
        audited=checked, references=lu_count, systems=len(refs), captures=len(records)
    )


def timing():
    observations = {r["run"]: r for r in table("timing/raw")}
    blocks = defaultdict(list)
    for r in table("timing/pairs"):
        a, b = observations[r["run_a"]], observations[r["run_b"]]
        assert (
            a["threads"] == b["threads"] == r["threads"]
            and a["repeat"] == b["repeat"] == r["repeat"]
        )
        assert a["group"] == b["group"] == r["group"]
        for k in (
            "wall_s",
            "solver_s",
            "solver_cpu_s",
            "cpu_s",
            "peak_MiB",
            "peak_commit_MiB",
        ):
            if not a.get(k) or not b.get(k):
                continue
            x, y = float(a[k]), float(b[k])
            assert math.isclose(
                100 * (y / x - 1),
                float(r[k + "_pct"]),
                rel_tol=2.0e-11,
                abs_tol=4.0e-14,
            )
        blocks[(r["group"], r["threads"], r["control"], r["candidate"])].append(r)
    for s in table("timing/summary"):
        z = blocks[(s["group"], s["threads"], s["control"], s["candidate"])]
        assert int(s["pairs"]) == len(z) == len({v["repeat"] for v in z})
        assert statistics.median(float(v["solver_s_pct"]) for v in z) == float(
            s["solver_s_pct"]
        )
    return dict(contrasts=len(blocks), timing_rows=len(observations))


def expand(value):
    obtained = set()
    for part in value.split():
        edges = list(map(int, part.split("..")))
        assert len(edges) in (1, 2) and 0 <= edges[0] <= edges[-1] <= 360
        for angle in range(edges[0], edges[-1] + 1):
            assert angle not in obtained
            obtained.add(angle)
    return obtained


def claims(failures):
    requested = {(x["id"], x["request"]): x for x in read(ROOT / "requests.json")}
    active = set()
    proposed = {
        (x["run"], x["index"]) for x in table("proposals") if int(x["rank"] or 0) > 0
    }
    for q in table("qr"):
        assert q["entries_exact"] == "True"
        if int(q["elided"]) > 0 and (q["run"], q["index"]) in proposed:
            active.add((q["run"], q["index"]))
    narrowed = defaultdict(set)
    for x in table("batches"):
        if (
            (x["run"], x["index"]) in active
            and int(x["accepted_batches"]) == 1
            and int(x["fallback_batches"]) == 0
        ):
            start = int(x["start_angle"])
            narrowed[x["run"], x["pol"]].update(range(start, start + int(x["count"])))
    by = defaultdict(list)
    for r in failures:
        target = requested[(r["id"], r["request"])]
        assert all(
            r[k] == target[k]
            for k in (
                "key",
                "fit",
                "pol",
                "metric",
                "classification",
                "plan",
                "prior",
                "prior_mesh",
                "prior_field",
            )
        )
        by[r["key"]].append(r)
    detail = {(r["run"], r["pol"]): r for r in table("accuracy")}
    for key, groups in by.items():
        per = defaultdict(dict)
        for r in table("columns/" + key + "-lu"):
            per[r["run"], r["pol"]][int(r["angle"])] = r
        for r in groups:
            met = r["metric"]
            lim = FIELD if met == "field" else LIMIT
            pol = r["pol"]
            target = expand(r["target"])
            regression = r["classification"] == "new vs ordinary"
            tests = {}
            scaled = {}
            for code in "BQR":
                run = key + "-" + code + r["fit"]
                stored = per[run, pol]
                assert len(stored) == int(r["count"])
                assert detail[run, pol]["mesh"] == r["prior_mesh"]
                scale = (
                    float(r["request_peak"]) / float(r["full_peak"])
                    if met == "field"
                    else 1.0
                )
                tests[code] = {a for a, v in stored.items() if float(v[met]) > lim}
                scaled[code] = {
                    a for a, v in stored.items() if float(v[met]) * scale > lim
                }
                assert tests[code] == expand(r[code + "_mask"])
                assert len(tests[code]) == int(r[code + "_miss"]) and len(
                    scaled[code]
                ) == int(r[code + "_scaled"])
                assert int(r[code + "_narrowed_angles"]) == len(narrowed[run, pol])
                if code == "B":
                    continue
                eligible = tests[code] & scaled[code] & target
                if regression:
                    eligible -= tests["B"] | scaled["B"]
                if r["request"] == "active":
                    eligible &= narrowed[run, pol]
                assert eligible == expand(r[code + "_reproduced_mask"]) and len(
                    eligible
                ) == int(r[code + "_reproduced"])
            for a, b in (("B", "Q"), ("B", "R"), ("Q", "R")):
                assert tests[b] - tests[a] == expand(r[b + "_vs_" + a + "_new_mask"])
                assert tests[a] - tests[b] == expand(r[b + "_vs_" + a + "_fixed_mask"])
    return len(by)


def clean_fields():
    # Reconstruct every clean complex pair from the corresponding audited
    # fields and the sparse changed-value table. Verify the original digest.
    altered = {}
    for v in table("timing/changed_fields"):
        key = v["run"], v["pol"], int(v["angle"])
        assert key not in altered
        altered[key] = complex(float(v["real"]), float(v["imag"]))
    fingerprints = {
        r["run"]: r["field_hash"] for r in table("runs") if r["profile"] == "plain"
    }
    by_ref = defaultdict(lambda: defaultdict(dict))
    for v in table("plain_fields"):
        by_ref[v["lu"]][v["run"]][v["pol"]] = v
    count = len(altered)
    changed_pass = 0
    checked = 0
    for ref, jobs in by_ref.items():
        controls = {
            item["capture"] for parts in jobs.values() for item in parts.values()
        }
        source = {
            (r["run"], r["pol"], int(r["angle"])): complex(
                float(r["real"]), float(r["imag"])
            )
            for r in table("columns/" + ref)
            if r["run"] in controls
        }
        target = {
            (r["pol"], int(r["angle"])): complex(float(r["real"]), float(r["imag"]))
            for r in table("dense/" + ref)
        }
        peak = {p: max(abs(target[p, a]) for a in range(361)) for p in POL}
        for name, data in jobs.items():
            assert set(data) == set(POL)
            digest = sha256()
            stats = {p: [0.0, 0.0, 0] for p in POL}
            for angle in range(361):
                for pol in POL:
                    value = source[data[pol]["capture"], pol, angle]
                    y = altered.pop((name, pol, angle), value)
                    digest.update(struct.pack("<dd", y.real, y.imag))
                    a = abs(value - y) / peak[pol]
                    b = abs(target[pol, angle] - y) / peak[pol]
                    z = stats[pol]
                    z[0] = max(z[0], a)
                    z[1] = max(z[1], b)
                    z[2] += int(b > FIELD)
                    changed_pass += int(
                        (b > FIELD)
                        != (abs(target[pol, angle] - value) / peak[pol] > FIELD)
                    )
                    checked += 1
            assert digest.hexdigest() == fingerprints.pop(name), name
            for pol, r in data.items():
                a, b, n = stats[pol]
                assert n == int(r["field_miss"])
                assert math.isclose(
                    a, float(r["vs_capture_max"]), rel_tol=2e-14, abs_tol=1e-28
                )
                assert math.isclose(
                    b, float(r["vs_lu_max"]), rel_tol=2e-14, abs_tol=1e-28
                )
                assert (a == 0) == (r["equal"] == "True")
    assert not fingerprints and not altered
    return dict(
        clean_field_columns=checked,
        changed_complex_values=count,
        clean_vs_capture_field_flips=changed_pass,
    )


def descendants():
    """Verify scope, identity, CPU counter arithmetic and concurrent sampled peaks."""
    snap = {(x["kind"], x["job"]): x for x in table("timing/tree_runs")}
    ids = {(kind, label) for kind, label in snap if kind == "time"}
    assert len(ids) == 54 and len(snap) == 65
    sums = defaultdict(float)
    slots = defaultdict(set)
    for row in table("timing/tree_handles"):
        k = row["kind"], row["job"]
        slot = int(row["slot"])
        assert k in snap and slot not in slots[k]
        slots[k].add(slot)
        cpu = float(row["system_s"]) + float(row["user_s"])
        sums[k] += cpu
        if slot == 0:
            assert math.isclose(float(snap[k]["parent_cpu_s"]), cpu)
    peaks = defaultdict(Counter)
    span = defaultdict(dict)
    for row in table("timing/tree_samples"):
        k = row["kind"], row["job"]
        ref = snap[k]
        entries = json.loads(row["active"])
        assert all(p[0] in slots[k] for p in entries)
        assert int(row["sample"]) == peaks[k]["count"]
        peaks[k]["count"] += 1
        for i, m in ((2, "rss"), (3, "private")):
            t = sum(p[i] for p in entries)
            assert t == int(row[m] or 0)
            peaks[k][m] = max(peaks[k][m], t)
        for z in ("flat_begin", "flat_end"):
            if float(row["t"]) == float(ref[z]):
                span[k][z] = float(row["child_cpu"])
    for k, v in snap.items():
        assert math.isclose(float(v["tree_cpu_s"]), sums[k], abs_tol=1e-8)
        assert peaks[k]["count"] == int(v["sample_count"])
        assert int(v["retained_handles"]) == len(slots[k])
        for m in ("rss", "private"):
            assert peaks[k][m] / (2**20) == float(v["sampled_tree_" + m + "_MiB"])
        delta = span[k]["flat_end"] - span[k]["flat_begin"]
        assert math.isclose(float(v["cpu_during_flat_s"]), delta, abs_tol=1e-8)
    n = 0
    for row in table("timing/tree_pairs"):
        matches = [
            x
            for k, x in snap.items()
            if k in ids and x["key"] == row["key"] and x["repeat"] == row["repeat"]
        ]
        assert len(matches) == 3
        assert (
            "".join(v["arm"] for v in sorted(matches, key=lambda x: x["start"]))
            == row["sequence"]
        )
        data = {x["arm"]: x for x in matches}
        for metric in (
            "solver_s",
            "tree_cpu_s",
            "sampled_tree_rss_MiB",
            "sampled_tree_private_MiB",
        ):
            a, b = [float(data[row[key]][metric]) for key in ("control", "candidate")]
            assert math.isclose(
                float(row[metric + "_pct"]), 100 * (b / a - 1), abs_tol=1e-9
            )
        n += 1
    assert n == 36
    return dict(
        tree_replays=len(ids), stack_probes=len(snap) - len(ids), replay_contrasts=n
    )


def extended_checks():
    masks = {}
    for row in table("accuracy"):
        m = {
            name: expand(row[name + "_mask"])
            for name in ("physical", "equilibrated", "field")
        }
        m["any"] = set.union(*m.values())
        masks[row["run"], row["pol"]] = m
    direct = 0
    for x in table("direct_masks"):
        auto = masks[x["run"], x["pol"]]
        off = masks[x["direct"], x["pol"]]
        for key in auto:
            u, v = auto[key], off[key]
            for category, angles in (
                ("both", u & v),
                ("off_only", v - u),
                ("auto_only", u - v),
                ("auto", u),
                ("off", v),
            ):
                name = key + "_" + category
                assert len(angles) == int(x[name]) and angles == expand(
                    x[name + "_mask"]
                )
        direct += 1
    additions = set()
    cleared = 0
    for r in table("scope_members"):
        if r["scope"] != "archive":
            continue
        for pol in POL:
            x = masks[r["run"], pol]["any"]
            y = masks[r["run"].replace("-R", "-B"), pol]["any"]
            additions.update((r["run"], pol, j) for j in x - y)
            cleared += len(y - x)
    retrieved = list(table("archive_additions"))
    assert len(additions) == len(retrieved)
    assert additions == {(v["run"], v["pol"], int(v["angle"])) for v in retrieved}
    for s in retrieved:
        for arm in "BQR":
            m = masks[s["run"].replace("-R", "-" + arm), s["pol"]]
            assert s[arm + "_mask"] == "".join(
                k[0]
                for k in ("physical", "equilibrated", "field")
                if int(s["angle"]) in m[k]
            )
    paths = defaultdict(list)
    for x in table("timing/raw"):
        if x["kind"] != "frequency":
            paths[x["group"], x["threads"], x["mode"], x["repeat"]].append(x)
    orders = defaultdict(set)
    for (g, t, fit, n), run in paths.items():
        order = "".join(x["arm"] for x in sorted(run, key=lambda x: x["start"]))
        assert sorted(order) == list("BQR") and all(x["sequence"] == order for x in run)
        orders[g, t, fit].add(order)
    assert (
        len(orders) == 43
        and len(paths) == 258
        and all(len(v) == 6 for v in orders.values())
    )
    return dict(
        direct_channels=direct,
        archive_added=len(additions),
        archive_removed=cleared,
        clean_settings=len(orders),
        ordered_triplets=len(paths),
    )


def inventory():
    jobs = {}
    for p in sorted((ROOT / "plans").glob("*.json")):
        for j in read(p):
            assert j["label"] not in jobs, j["label"]
            jobs[j["label"]] = j
    rejected = {r["run"] for r in table("strict_rejections")}
    success = {r["process"] for r in table("processes")}
    assert not (success & rejected) and success | rejected == set(jobs), set(jobs) ^ (
        success | rejected
    )
    solves = {}
    for name in success:
        job = jobs[name]
        if "steps" in job:
            for step in job["steps"]:
                solves[name + "/" + step["label"]] = step
        else:
            solves[name] = job
    items = {r["run"]: r for r in table("runs")}
    assert set(solves) == set(items)
    captures = {k for k, r in solves.items() if r["profile"] == "capture"}
    direct = {k for k, r in solves.items() if r["profile"] == "lu"}
    plain = {k for k, r in solves.items() if r["profile"] == "plain"}
    combined = list(table("combined"))
    assert captures == {r["run"] for r in combined} and direct == {
        r["lu"] for r in combined
    }
    assert {(k, p) for k in plain for p in POL} == {
        (r["run"], r["pol"]) for r in table("plain_fields")
    }
    for k, v in solves.items():
        r = items[k]
        assert (v["threads"], v["degree"], v["count"], v["width"]) == tuple(
            int(r[x]) for x in ("threads", "degree", "count", "width")
        )
        assert (v["arm"], v["mode"], v["case"], v["rhs"]) == tuple(
            r[x] for x in ("arm", "mode", "case", "rhs")
        )
        if v["profile"] == "plain":
            assert float(r["observer_s"]) == 0 and r["quality_gate"] == "True"
        assert r["quality_gate"] == "True" or r["diagnostic"] == "True"
    assert all(r["forecast_discount_applied"] != "True" for r in table("forecast"))
    assert all(
        r["matrix_charged_in_full"] == "True" and r["released"] == "True"
        for r in table("mappings")
    )
    for p in table("diagnostics/index"):
        d = read(OUT / "diagnostics" / (p["tag"] + ".json"))
        script = ROOT / "scripts" / (p["test"] + ".py")
        assert sha256(script.read_bytes()).hexdigest() == d["signature"]["script"]
    return dict(
        planned_processes=len(jobs),
        executed=len(success),
        rejected=len(rejected),
        independent_references=len(direct),
        fresh_timing_processes=len({items[x]["process"] for x in plain}),
        clean_calls=len(plain),
    )


def raw_coverage():
    """Check index structure and links. Actual bytes require raw_index.py in the lab."""
    entries = {}
    size = 0
    with gzip.open(ROOT / "raw-sha256.csv.gz", "rt", encoding="ascii", newline="") as f:
        for r in csv.DictReader(f):
            key, digest = r["relative_path"], r["sha256"]
            assert key not in entries and not Path(key).is_absolute()
            assert not {".", "..", "", "scratch"} & set(key.split("/"))
            assert all(c.isalnum() or c in "._-/" for c in key)
            assert len(digest) == 64 and len(bytes.fromhex(digest)) == 32
            assert int(r["bytes"]) >= 0
            entries[key] = digest
            size += int(r["bytes"])
    for r in read(OUT / "unit.json"):
        assert entries[f"tests-{r['arm']}.txt"] == r["raw_sha256"]
    for r in table("processes"):
        assert r["process"] + "/done.json" in entries
    for r in table("strict_rejections"):
        assert r["run"] + "/rejection.json" in entries
    for r in table("runs"):
        assert r["run"] + "/fields.npy" in entries
    for r in table("timing/tree_runs"):
        assert f"tree/{r['kind']}/{r['job']}/done.json" in entries
    for r in table("diagnostics/index"):
        assert f"diagnostics/{r['tag']}/completed.json" in entries
    refs = {r["run"]: r["lu"] for r in table("combined")}
    batches = 0
    for row in table("batches"):
        name, index = row["run"], row["index"]
        if name not in refs:
            continue
        for k in "brx":
            assert f"{name}/{index}-{k}.npy" in entries
        assert f"{refs[name]}/comparison-{name}-{index}.npz" in entries
        batches += 1
    assert batches == sum("/comparison-" in k and k.endswith(".npz") for k in entries)
    return dict(indexed_files=len(entries), indexed_bytes=size, indexed_batches=batches)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--partial", action="store_true")
    p.add_argument("--no-manifest", action="store_true")
    opts = p.parse_args()
    if not __debug__:
        raise SystemExit("Use normal Python with assertions enabled")
    results = {}
    if not opts.no_manifest:
        results["files"] = check_sums()
    results["snapshots"] = baseline()
    results.update(accuracy())
    if (OUT / "timing/raw.csv").is_file():
        results.update(timing())
        results.update(clean_fields())
    failures = list(table("failure_groups"))
    results["replayed_group_requests"] = len(failures)
    results["distinct_replay_grids"] = claims(failures)
    if not opts.partial:
        results.update(inventory())
        if (ROOT / "raw-sha256.csv.gz").is_file():
            results.update(raw_coverage())
        results.update(extended_checks())
        results.update(descendants())
        assert (
            len(failures) == 408
            and len({(r["id"], r["request"]) for r in failures}) == 408
        )
        assert len(list(table("strict_rejections"))) == 14
        assert len(list(table("linux_pairs"))) == 56
        for t in ("1", "4"):
            for f in "sw":
                for a in "BQ":
                    matches = [
                        r
                        for r in table("timing/summary")
                        if r["group"] == "band"
                        and r["threads"] == t
                        and r["control"] == a + f
                        and r["candidate"] == "R" + f
                    ]
                    assert len(matches) == 1 and int(matches[0]["pairs"]) >= 4
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
