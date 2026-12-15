"""Check the published Windows evidence without Git, Windows, NumPy or field exports."""

import csv
import itertools
import json
import math
import sys
from pathlib import Path
from statistics import mean

if not __debug__:
    raise RuntimeError("Run without -O.")
BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results"
ORDER = ("A1", "B1", "B2", "A2")
summary = json.loads((BASE / "summary.json").read_text(encoding="utf-8"))


def read(name):
    with (BASE / (name + ".csv")).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def index(name, *keys):
    rows = read(name)
    data = {tuple(row[k] for k in keys): row for row in rows}
    assert len(data) == len(rows), f"Duplicate key in {name}"
    return data


def close(x, y):
    assert math.isclose(float(x), float(y), rel_tol=1e-12, abs_tol=1e-10), (x, y)


def verify():
    assert tuple(summary["order"]) == ORDER
    runs = index("runs", "run")
    assert list(runs) == [(n,) for n in ORDER]
    assert len({v["field_hash"] for v in runs.values()}) == 1
    series = index("timings", "run", "GHz")
    trace = index("telemetry", "run", "GHz")
    work = index("work", "run", "GHz", "pol")
    assert len(series) == len(trace) == 40 and len(work) == 80
    stage = index("stages", "stage")
    freqs = [str(f) for f in range(1, 11)]
    for n in ORDER:
        run = runs[n,]
        assert int(run["fields"]) == 7220 and len(run["field_hash"]) == 64
        group = [series[n, f] for f in freqs]
        for key, label in [
            ("assembly_s", "compressed_assembly"),
            ("factorization_s", "factorization"),
        ]:
            close(sum(float(row[key]) for row in group), run[key])
            close(run[key], stage[label,][n])
        assert (
            sum(float(row["seconds"]) for row in group)
            <= float(run["driver_s"])
            <= float(run["seconds"])
        )
        for f in freqs:
            row = series[n, f]
            t = trace[n, f]
            close(row["seconds"], t["wall_s"])
            close(row["sampled_MiB"], t["sampled_peak_MiB"])
            assert (
                float(t["sampled_peak_MiB"])
                <= float(t["cumulative_peak_MiB"])
                <= float(run["peak_MiB"])
            )
            assert row["quality_pass"] == "True" and row["backend"] == "cpu_hmatrix"
            assert 0 <= float(row["sampled_backward_error"]) <= 1e-12
            assert 0 <= float(row["max_accepted_backward"]) <= 1e-12
            assert 0 <= float(row["sampled_row_error"]) <= 1e-11
            for pol in ("VV", "HH"):
                record = work[n, f, pol]
                assert row["dofs"] == record["unknowns"]
                assert 0 <= float(record["sampled_backward"]) <= 1e-12
                assert 0 <= float(record["accepted_backward"]) <= 1e-12
                for k in record.keys() - {
                    "run",
                    "validation_seed",
                    "sampled_backward",
                    "accepted_backward",
                    "residual",
                }:
                    assert record[k] == work["A1", f, pol][k], (n, f, pol, k)
        close(trace[n, "10"]["cumulative_peak_MiB"], run["peak_MiB"])
    for stat in read("paired"):
        key = stat["metric"]
        a, b, c, d = [float(runs[n,][key]) for n in ORDER]
        for suffix, x, y in [("1", a, b), ("2", d, c), ("", mean([a, d]), mean([b, c]))]:
            close(y - x, stat["change" + suffix])
            close(100 * (y - x) / x, stat["percent" + suffix])
        close(abs(d - a), stat["repeat_A"])
        close(abs(c - b), stat["repeat_B"])
        print(
            f"{key:18} A {mean([a, d]):9.3f}   B {mean([b, c]):9.3f}   {float(stat['percent']):+.3f}%"
        )
    fields = index("field_checks", "reference", "other", "GHz", "channel")
    assert len(fields) == 120
    pairs = tuple(itertools.combinations(("A1", "B1", "A2", "B2"), 2))
    for (x, y), f, pol in itertools.product(pairs, freqs, ("VV", "HH")):
        r = fields[x, y, f, pol]
        assert int(r["values"]) == 361 and int(r["different"]) == 0
        assert r["bitwise"] == r["exact"] == "True" and math.isfinite(float(r["reference_peak"]))
        assert float(r["reference_peak"]) > 0 and float(r["absolute"]) == float(r["relative"]) == 0
    retries = index("retries", "run", "GHz", "polarization")
    assert set(retries) == set(itertools.product(ORDER, ["8", "9", "10"], ["HH"]))
    assert all(
        int(r["rejected_columns"]) == 256
        and float(r["rejected_max_error"]) > 1e-12 >= float(r["final_max_sampled"])
        for r in retries.values()
    )
    assert summary["tests"]["counts"] == {
        "A-tests0": 142,
        "A-tests1": 142,
        "B-tests0": 146,
        "B-tests1": 146,
    }
    audits = index("audit", "revision", "projection", "case")
    batches = read("all_rows")
    assert len(audits) == 12 and len(batches) == 48
    for case in ("foil2", "bridge60", "sheet40"):
        assert len({audits[k, p, case]["raw_hash"] for k, p in itertools.product("AB", "01")}) == 1
        for k, p in itertools.product("AB", "01"):
            a = audits[k, p, case]
            group = [
                r for r in batches if (r["revision"], r["projection"], r["case"]) == (k, p, case)
            ]
            assert len(group) == 4 and sum(int(r["columns"]) for r in group) == 144
            assert all(r["rows"] == a["dofs"] for r in group)
            for key in ("physical", "equilibrated"):
                assert 0 <= float(a[key]) <= 1e-12
                assert float(a[key]) == max(float(r[key]) for r in group)
            assert all(0 <= float(a[pol]) <= 1e-10 for pol in ("VV", "HH"))
            assert bool(a["fallback"]) == (case == "sheet40")
    pause = max(trace.values(), key=lambda t: float(t["no_cpu_s"]))
    print("Longest unchanged CPU counter (s)", pause["run"], pause["GHz"], "GHz", pause["no_cpu_s"])
    print("Tables agree across 4 sweeps, 120 field comparisons and 12 dense audits.")
    print(
        "This checks recorded results only. Validating raw fields requires the native reproduction."
    )


if __name__ == "__main__":
    verify()
