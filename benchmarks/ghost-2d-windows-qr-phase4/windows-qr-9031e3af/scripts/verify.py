"""Offline package verifier. Python standard library only. Run with assertions enabled."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import statistics
import struct
from collections import defaultdict

from tables import OUT, read_table

ROOT = OUT.parent
POLS = ("VV", "HH")
GATES = {"physical": 1.0e-12, "equilibrated": 1.0e-12, "field": 1.0e-10}
PEAKS = list(GATES) + ["retained_p", "operator_p", "retained_e", "operator_e", "relative_L2"]


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_integrity():
    inventory = ROOT / "SHA256SUMS.txt"
    expected = {}
    for line in inventory.read_text(encoding="utf8").splitlines():
        h, k = line.split("  ", 1)
        assert len(h) == 64 and k not in expected and (ROOT / k).resolve().is_relative_to(ROOT)
        expected[k] = h
    contents = {
        p.relative_to(ROOT).as_posix()
        for p in ROOT.rglob("*")
        if p.is_file() and p != inventory and "__pycache__" not in p.parts
    }
    assert contents == set(expected), contents.symmetric_difference(expected)
    for k, h in expected.items():
        assert digest(ROOT / k) == h, k
    print(f"Checksums verified for {len(expected):,} evidence files.")


def close(x, y):
    assert (
        math.isfinite(float(x))
        and math.isfinite(float(y))
        and math.isclose(float(x), float(y), rel_tol=2.0e-12, abs_tol=0)
    ), (x, y)


def recheck(v):
    assert math.isfinite(v.real) and math.isfinite(v.imag)
    return v


def field_hash(data):
    sha = hashlib.sha256()
    assert len(data["VV"]) == len(data["HH"])
    for a, b in zip(data["VV"], data["HH"], strict=True):
        for z in (a, b):
            sha.update(struct.pack("<dd", z.real, z.imag))
    return sha.hexdigest()


def unique(table, key, folder):
    rows = {}
    for a in read_table(table, folder):
        ident = tuple(a[k] for k in key.split())
        assert ident not in rows, (table, ident)
        rows[ident] = a
    return rows


def audit(folder=OUT):
    main = folder == OUT
    runs = {k[0]: r for k, r in unique("runs", "run", folder).items()}
    summary = unique("accuracy", "run pol", folder)
    sections = unique("sections", "run batch", folder)
    count = 0
    refs = 0
    accepted = 0
    journals = defaultdict(set)
    all_sections = set()
    for (key, pol), s in summary.items():
        assert s["lu"] in runs and key in runs
        journals[s["lu"]].add(key)
    assert set(journals) == {k for k, r in runs.items() if r["profile"] == "lu"}
    assert set(summary) == {(k, p) for k, r in runs.items() if r["profile"] == "capture" for p in POLS}
    for lu, keys in journals.items():
        reference = defaultdict(list)
        grid = defaultdict(list)
        pmax = defaultdict(float)
        emax = defaultdict(float)
        for d in read_table("dense/" + lu, folder):
            p = d["pol"]
            i = int(d["position"])
            assert p in POLS and d["lu"] == lu and len(reference[p]) == i
            reference[p].append(recheck(complex(float(d["real"]), float(d["imag"]))))
            grid[p].append(float(d["angle"]))
            assert all(0 <= float(d[k]) <= GATES[k] for k in ("physical", "equilibrated"))
            pmax[p] = max(pmax[p], float(d["physical"]))
            emax[p] = max(emax[p], float(d["equilibrated"]))
        assert field_hash(reference) == runs[lu]["field"] and grid["VV"] == grid["HH"]
        n = len(grid["VV"])
        assert n == (361 if main else int(runs[lu]["angles"])) and len(set(grid["VV"])) == n
        refs += 2 * n
        peak = {p: max(map(abs, reference[p])) for p in POLS}
        curves = {k: defaultdict(list) for k in keys}
        values = defaultdict(list)
        bysection = defaultdict(list)
        for r in read_table("columns/" + lu, folder):
            name, pol = r["run"], r["pol"]
            i = int(r["position"])
            assert name in keys and pol in POLS and i == len(curves[name][pol])
            assert float(r["angle"]) == grid[pol][i]
            z = recheck(complex(float(r["real"]), float(r["imag"])))
            curves[name][pol].append(z)
            v = {k: float(r[k]) for k in PEAKS}
            assert all(math.isfinite(x) and x >= 0 for x in v.values())
            for prefix, g in (("p", "physical"), ("e", "equilibrated")):
                num, den = float(r[prefix + "_num"]), float(r[prefix + "_den"])
                assert 0 < den < math.inf and 0 <= num < math.inf
                independent = num / den
                close(independent, v[g])
                assert (independent > GATES[g]) == (v[g] > GATES[g])
                x, y = v["retained_" + prefix], v["operator_" + prefix]
                assert abs(x - y) <= v[g] + (x + y) * 2.0e-12 and v[g] <= (x + y) * (1 + 2.0e-12)
            fn = abs(z - reference[pol][i]) / peak[pol]
            close(fn, v["field"])
            assert (fn > GATES["field"]) == (v["field"] > GATES["field"])
            bad = any(v[k] > limit for k, limit in GATES.items())
            v["any"] = bad
            values[(name, pol)].append(v)
            bysection[(name, r["batch"])].append(v)
            accepted += int(not bad)
            count += 1
        for key in keys:
            assert field_hash(curves[key]) == runs[key]["field"]
            for pol in POLS:
                t = summary[(key, pol)]
                assert int(t["columns"]) == n and runs[key]["snapshot"] == runs[lu]["snapshot"]
                close(peak[pol], t["peak"])
                close(t["lu_physical"], pmax[pol])
                close(t["lu_equilibrated"], emax[pol])
                v = values[(key, pol)]
                assert len(v) == n
                for k in PEAKS:
                    best = max(range(n), key=lambda j: v[j][k])
                    assert (
                        float(t[k]) == v[best][k]
                        and int(t[k + "_index"]) == best
                        and float(t[k + "_angle"]) == grid[pol][best]
                    )
                assert int(t["hidden_e"]) == sum(
                    r["retained_e"] <= 1.0e-12 < r["equilibrated"] for r in v
                )
                for k, limit in GATES.items():
                    assert int(t[k + "_miss"]) == sum(r[k] > limit for r in v)
                assert int(t["any_miss"]) == sum(r["any"] for r in v)
                assert t["pass"] == str(not any(r["any"] for r in v))
                for x in ("physical", "field", "retained_e", "operator_e"):
                    assert float(t[x + "_at_e"]) == v[int(t["equilibrated_index"])][x]
        for k, vals in bysection.items():
            a = sections[k]
            assert k not in all_sections and a["lu"] == lu and len(vals) == int(a["count"])
            all_sections.add(k)
            for field, limit in GATES.items():
                assert int(a[field + "_miss"]) == sum(r[field] > limit for r in vals)
            assert sum(r["any"] for r in vals) == int(a["any_miss"])
    assert all_sections == set(sections)
    assert accepted == count - sum(int(r["any_miss"]) for r in summary.values())
    print(
        f"{folder.name} · {len(journals):,} independent dense references, {refs:,} LU columns, {count:,} audited vectors and {len(summary) // 2:,} complete comparisons."
    )
    print(
        f"Recalculated outcomes across all controls and variants · {accepted:,} pass, {count - accepted:,} over one or more limits."
    )
    return runs, summary


def check_primary(runs, summary):
    for n in (4, 1):
        for pre in ("s", "w", "t"):
            stem = f"main{n}-{pre}"
            before = f"switch{n}-{pre}"
            for suffix, clean in (("idle", "auto"), ("idleoff", "off"), ("qroff", "off")):
                old, new = runs[stem + "-" + clean], runs[before + "-" + suffix]
                assert all(old[k] == new[k] for k in ("field", "hash_x", "hash_b", "snapshot", "dofs"))
            for suffix in ("auto", "off"):
                assert runs[stem + "-" + suffix]["support_qr_attempts"] == "0"
            t = runs[before + "-qr"]
            assert (
                t["dofs"] == "5832"
                and t["snapshot"] == "5fc52926bd9b15f4f763c6d03980c7986fb1bf28a7f4a4fc5c2b57eb16d7fde2"
            )
            assert int(t["support_qr_attempts"]) == 4 and int(t["support_rows_skipped"]) == 7840
            ordinary = sum(int(summary[(stem + "-auto", p)]["equilibrated_miss"]) for p in POLS)
            candidate = sum(int(summary[(before + "-qr", p)]["equilibrated_miss"]) for p in POLS)
            print(f"T{n} {pre} · equilibrated misses {ordinary} ordinary / {candidate} support")
        for pre in ("w", "t"):
            group = [f"switch{n}-{pre}-qr"] + [
                f"{case}{n}-{pre}-qr" for case in ("coat", "coatHigh", "coatSkew", "coatIBC", "coatMag")
            ]
            if all(k in runs for k in group):
                failures = sum(int(summary[k, p]["any_miss"]) for k in group for p in POLS)
                print(f"T{n} {pre} · {4332 - failures:,}/4,332 pass on original six with support")


def history():
    def original(tag):
        with gzip.open(
            OUT / "history" / (tag + "-columns.csv.gz"), "rt", encoding="utf8", newline=""
        ) as fp:
            return [r for r in csv.DictReader(fp) if r["case"] == "coatLarge" and r["rhs"] == "auto"]

    a, b = original("original"), original("baseline")
    assert a == b and len(a) == 2888


def jobs(runs, partial=False):
    items = [j for p in sorted((ROOT / "plans").glob("*.json")) for j in read(p)]
    manifest = {j["label"]: j for j in items}
    assert len(manifest) == len(items)
    assert set(runs) <= set(manifest) and (partial or set(runs) == set(manifest))
    stamps = read(OUT / "frozen.json")
    for k, h in stamps.items():
        if k.startswith(("lab/", "ladder/", "tile_lab/", "tile_ladder/")):
            path = OUT / "adapters" / k
        else:
            path = ROOT / ("scripts" if k.endswith(".py") else ".") / k
        assert hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == h
    assert digest(ROOT / "support-9031e3af.patch") == read(ROOT / "patch.json")["patch_sha256"]
    settings = read(OUT / "settings.json")
    specs = read(OUT / "inputs.json")
    batches = defaultdict(list)
    for b in read_table("batches"):
        batches[b["run"]].append(b)
    factors = unique("factors", "run pol", OUT)
    assert len(factors) == 2 * len(runs)
    for key, x in runs.items():
        job = manifest[key]
        assert x["variant"] == job["variant"] and x["profile"] == job["profile"]
        assert x["quality_gate"] == "True" and x["snapshot"] == specs[x["input"]]["snapshot_sha256"]
        opts = settings[x["settings"]]
        assert opts["env"]["GHOST_2D_COATING_POTENTIAL"] == "standard"
        assert opts["options"]["assembly_threads"] == opts["options"]["blas_threads"] == job["threads"]
        if job["path"] != "qr":
            assert int(x["support_qr_attempts"]) == 0
        for p in POLS:
            f = factors[key, p]
            assert f["input_columns"] == "361"
            if f["operator"] == "hmatrix":
                assert (
                    f["extended_cluster_limit"] == "1024"
                    and float(f["exact_sample_row_limit"]) == 1.0e-12
                )
                assert float(f["max_sampled_backward_error"]) <= 1.0e-12
        if job["profile"] == "plain":
            assert not batches[key] and float(x["observer_s"]) == 0
            assert (x["field"] == runs[job["capture"]]["field"]) == (x["same_field"] == "True")
        else:
            bs = batches[key]
            assert sum(int(b["count"]) for b in bs) == sum(int(b["logical_count"]) for b in bs) == 722
            for source, k in (("rhs", "hash_b"), ("solution", "hash_x")):
                assert hashlib.sha256(json.dumps([b[source] for b in bs]).encode()).hexdigest() == x[k]
            assert sum(int(b["support_rows_skipped"]) for b in bs) == int(x["support_rows_skipped"])
    print("Manifest entries checked", len(runs))


def coverage(runs):
    # Bind accounting counters to each recorded proposal and live numerical check.
    blocks = {(r["run"], r["index"]): r for r in read_table("batches")}
    totals = defaultdict(int)
    errors = defaultdict(int)
    attempts = defaultdict(set)
    for file in sorted((OUT / "native").glob("*.csv.gz")):
        for c in read_table("native/" + file.name.removesuffix(".csv.gz")):
            k = (c["run"], c["batch"])
            b = blocks[k]
            assert b["pol"] == c["pol"] and int(c["failed"]) == int(float(c["checked"]) > 1e-12)
            assert 0 <= float(c["checked"]) < math.inf
            if c["sampled"] == "":
                assert b["factor"] == "CompressedFactor"
            else:
                assert 0 <= float(c["sampled"]) <= float(c["checked"])
            pos = int(c["position"])
            assert int(b["start"]) <= pos < int(b["start"]) + int(b["logical_count"])
            attempts[k].add(c["attempt"])
            totals[k] += 1
            errors[k] += int(c["failed"])
    for k, b in blocks.items():
        assert len(attempts[k]) == int(b["native_checks"])
        assert errors[k] == int(b["failed_count"])
        assert totals[k] == len(attempts[k]) * int(b["logical_count"])
        if errors[k] and b["factor"] == "HMatrixFactor":
            assert int(b["fallback_columns"]) == int(b["logical_count"]) and float(b["retry_s"]) > 0
    sheet = defaultdict(list)
    if (OUT / "sheet_checks.csv.gz").exists():
        for r in read_table("sheet_checks"):
            key = r["run"], r["batch"]
            b = blocks[key]
            assert r["pol"] == b["pol"] and int(r["index"]) == len(sheet[key])
            assert (r["kind"] == "basis") == (r["angle"] == "")
            assert 0 <= float(r["checked"]) <= 1e-12
            if r["sampled"]:
                assert 0 <= float(r["sampled"]) <= float(r["checked"])
            sheet[key].append(r)
    for key, b in blocks.items():
        assert int(b.get("correction_vectors") or 0) == len(sheet.get(key, []))
        if b.get("all_check_calls"):
            assert int(b["all_check_calls"]) == int(b["native_checks"]) + int(b["correction_checks"])
            close(b["all_check_s"], float(b["check_s"]) + float(b["correction_check_s"]))
    per_run = defaultdict(int)
    for (key, _), items in sheet.items():
        per_run[key] += len(items)
    for name, run in runs.items():
        if run["profile"] == "capture":
            assert int(run["sheet_corrected_columns"]) == per_run[name]
    print("Verified", sum(per_run.values()), "separate post-correction sheet checks.")
    calls = defaultdict(list)
    for z in read_table("qr"):
        assert z["entries_exact"] == "True"
        calls[z["run"], z["index"]].append(z)
    reduced = 0
    for a in read_table("proposals"):
        k = a["run"], a["index"]
        n, r = int(a["full_rows"]), int(a["rows"])
        assert int(blocks[k]["n"]) == n and int(a["skipped"]) == n - r
        if r < n:
            assert runs[a["run"]]["path"] == "qr" and int(a["active_rows"]) == r
            assert int(a["ncols"]) <= r
            reduced += 1
        qr = calls[k]
        assert all(int(z["passed_rows"]) == r for z in qr)
        assert int(a["qr_calls"]) == len(qr)
    print(
        f"Recomputed {sum(totals.values()):,} original trial decisions and checked {reduced:,} reduced QR proposals."
    )


def storage(runs):
    test = unique("tests/storage", "run", OUT)
    for (k,), z in test.items():
        assert z["mesh_match"] == z["rhs_match"] == z["solution_match"] == "True"
        assert z["field_match"] == str(runs[k]["field"] == runs[z["baseline"]]["field"])
        assert all(float(z[p + "_peak"]) <= 1e-10 for p in POLS)
    mapped = unique("mappings", "run pol", OUT)
    split = unique("split_channels", "run pol", OUT)
    for key, v in runs.items():
        kind = v["storage"] if v["profile"] == "lu" else ""
        assert int(v["mapped_bytes"]) == (16 * int(v["dofs"]) ** 2 if kind == "mapped" else 0)
        for p in POLS:
            assert ((key, p) in mapped) == (kind == "mapped")
            assert ((key, p) in split) == (kind in ("mapped", "split"))
            if (key, p) in split:
                r = split[key, p]
                assert r["device"] == "cpu" and r["precision"] == "double"
            if kind == "mapped":
                a = mapped[key, p]
                assert a["matrix_charged_in_full"] == a["released"] == "True"
                assert a["buffer_bytes"] == v["mapped_bytes"]
                assert (
                    int(a["admission_bytes"])
                    >= int(a["assembly_forecast_bytes"])
                    >= int(a["buffer_bytes"])
                )
    print(f"Verified {len(mapped):,} mapped buffers across {len(split):,} independent channel records.")


def sweep(plan, runs, full=False):
    folder = OUT / "series" / plan
    ordered = read(ROOT / "sequences" / (plan + ".json"))
    jobs = {x["label"]: x for x in ordered}
    series = {r["run"]: r for r in read_table("runs", folder)}
    assert set(jobs) == set(series) and len(jobs) == len(ordered)
    links = unique("linked", "label index", folder) if plan not in ("follow", "recheck") else {}
    base = unique("batches", "run index", OUT)
    steps = defaultdict(list)
    seen = set()
    for r in read_table("steps", folder):
        k = r["run"]
        steps[k].append(r)
        s = runs[r["source"]]
        assert r["n"] == s["dofs"] and r["variant"] == s["variant"]
        assert r["same_field"] == str(s["field"] == r["field"])
        if jobs[k]["profile"] == "capture":
            for ix in map(str, range(4)):
                h = r["label"], ix
                a, b = links[h], base[r["source"], ix]
                assert all(
                    a[f] == b[f] for f in ("solution", "retained_r", "mesh", "rhs", "pol", "count")
                )
                assert a["same_x"] == a["same_r"] == "True"
                seen.add(h)
    assert set(links) == seen
    for k, v in series.items():
        assert [int(r["frequency"]) for r in steps[k]] == jobs[k]["frequencies"]
        for t in (
            "solver_s",
            "solver_cpu_s",
            "factor_s",
            "assembly_s",
            "angular_s",
            "coefficients",
            "support_rows_skipped",
            "fallback_columns",
        ):
            if v.get(t) not in (None, ""):
                close(sum(float(s[t]) for s in steps[k] if s.get(t) not in (None, "")), v[t])
    if full:
        pair_checks(folder, series)
    print(
        f"{plan} · checked {len(links)} linked angular batches and {sum(map(len, steps.values()))} frequency solves."
    )


def pair_checks(folder, run_rows):
    t = unique("contrasts", "phase group", folder)
    pairs = unique("pairs", "pair", folder)
    bygroup = defaultdict(list)
    seen = set()
    for r in pairs.values():
        bygroup[r["phase"], r["group"]].append(r)
        pair = [r["run_A"], r["run_B"]]
        assert not seen.intersection(pair)
        seen.update(pair)
        for key in (
            "wall_s",
            "solver_s",
            "cpu_s",
            "peak_MiB",
            "peak_commit_MiB",
            "assembly_s",
            "factor_s",
            "angular_s",
        ):
            a, b = (float(run_rows[k][key]) for k in pair)
            close(b - a, r[key + "_delta"])
            close(100 * (b / a - 1), r[key + "_pct"])
    assert seen == {k for k, r in run_rows.items() if r["profile"] == "plain"}
    assert set(t) == set(bygroup)
    for key, v in bygroup.items():
        v = sorted(v, key=lambda r: int(r["repeat"]))
        assert len(v) >= 4 and int(t[key]["pairs"]) == len(v)
        assert [r["sequence"] for r in v] == ["AB", "BA"] * (len(v) // 2)
        for k in (
            "wall_s",
            "solver_s",
            "cpu_s",
            "peak_MiB",
            "peak_commit_MiB",
            "assembly_s",
            "factor_s",
            "angular_s",
        ):
            close(statistics.median(float(r[k + "_pct"]) for r in v), t[key][k + "_pct"])
    print(f"{folder.name} · {len(pairs):,} clean matched pairs, {len(t)} balanced contrasts")


def main():
    if not __debug__:
        raise SystemExit("Do not disable assertions")
    p = argparse.ArgumentParser()
    p.add_argument(
        "--development", action="store_true", help="Only inspect an incomplete research build"
    )
    a = p.parse_args()
    if not a.development:
        check_integrity()
    history()
    runs, summary = audit()
    check_primary(runs, summary)
    jobs(runs, a.development)
    coverage(runs)
    if (OUT / "mappings.csv").is_file():
        storage(runs)
    if not a.development:
        from air_costs import data as air_data
        from air_integrity import verify_air
        from boundary_table import evaluate as check_boundary
        from conditional_cost import check as check_conditional
        from cost_interaction import check_cost
        from cpu_repeat import verify_cpu
        from decimal_row import replay
        from delivery_check import verify_delivery
        from deviations import retests
        from joint import compare as check_joint
        from limits import compute as check_limits
        from list_ledger import ledger
        from population import assess as check_population
        from rebuild_paths import build as check_versions
        from reference_links import verify_links
        from series_tables import reduce_steps
        from stability import produce
        from sweep_context import verify_context
        from threshold_129 import verify_boundary as verify_threshold
        from trace_checks import all_traces
        from verify_equilibrium import verify as check_equilibrium
        from verify_latency import verify_latency
        from verify_lists import check_lists
        from verify_outputs import check_outputs
        from verify_physics import check_physics
        from verify_precision import check_precision
        from verify_projection import check as check_projection
        from verify_reference import check_reference
        from verify_sampling import check_replay
        from verify_short import verify_short
        from verify_sweep_watch import calculate as check_sweep_watch
        from verify_windows import check_windows
        from window_scores import assess

        audited = replay()
        reference = unique("row_check/decimal", "run precision", OUT)
        assert len(reference) == len(audited)
        for v in audited:
            original = reference[v["run"], str(v["precision"])]
            assert {k: str(x) for k, x in v.items()} == original
        all_traces()
        check_projection()
        verify_latency()
        check_sweep_watch()
        check_reference()
        check_limits(check=True)
        check_physics()
        check_precision()
        audit(OUT / "subsets")
        verify_short()
        check_equilibrium()
        assess()
        pair_checks(OUT, runs)
        check_joint()
        check_boundary()
        check_population()
        sweep("pilot", runs)
        for sequence in ("whole", "follow", "one", "recheck"):
            sweep(sequence, runs, True)
            reduce_steps(OUT / "series" / sequence)
        produce()
        check_cost()
        retests()
        verify_context()
        check_outputs(runs, summary)
        check_replay()
        check_conditional()
        verify_cpu()
        verify_delivery()
        check_versions()
        check_windows()
        verify_threshold()
        air_data()
        verify_air()
        verify_links()
        check_lists()
        ledger()
    print("Verification complete. Reported limit misses are observations.")


if __name__ == "__main__":
    main()
