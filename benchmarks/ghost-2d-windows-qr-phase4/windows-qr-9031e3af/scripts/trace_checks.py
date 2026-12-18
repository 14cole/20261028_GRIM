"""Standard-library audit of the failed row, projected fields and pre-retry replays."""

import math
from collections import defaultdict

from tables import OUT, read_table
from verify import GATES, close, recheck, unique


def z(r, k):
    return recheck(complex(float(r[k + "_re"]), float(r[k + "_im"])))


def csum(xs):
    return complex(math.fsum(v.real for v in xs), math.fsum(v.imag for v in xs))


def row_blocks():
    meta = unique("row_check/identity", "run", OUT)["coatSkewP3-w-qr",]
    ind = int(meta["peak_row"])
    assert ind == 2842
    original = list(read_table("row_check/" + meta["run"]))
    by = unique("row_check/by_fit", "run", OUT)
    slices = unique("row_check/slices", "run block", OUT)
    probes = unique("row_check/fixed_norm_probe", "run angle", OUT)
    count = 0
    for (name,), r in by.items():
        probes_for_fit = [probes[name, str(i)] for i in range(256)]
        assert sum(int(u["over"]) for u in probes_for_fit) == int(r["sample_proxy_exceedances"])
        assert max(float(u["combined"]) for u in probes_for_fit) == float(r["sample_proxy_peak"])
        for u in probes_for_fit:
            num = float(u["abs_row_residual"])
            close(num / float(u["physical_den"]), u["physical"])
            close(num * float(u["row_scale"]) / float(u["scaled_den"]), u["dimensionless"])
            measured = max(float(u["physical"]), float(u["dimensionless"]))
            assert measured == float(u["combined"]) and int(u["over"]) == int(
                measured > GATES["physical"]
            )
        groups = defaultdict(list)
        d = float(r["den"])
        assert d > 0 and int(r["row"]) == ind and r["mesh"] == meta["mesh"]
        assert int(r["n"]) == len(original) and int(r["angle"]) == int(meta["angle"])
        length = int(r["leaf_size"])
        leaves = int(r["leaves"])
        n = len(original)
        close(
            (1 - 1 / length) * (1 - (int(r["sample"]) - leaves) / (n - leaves)), r["miss_probability"]
        )
        terms = []
        errors = []
        a = []
        x = []
        for i, (u, c) in enumerate(zip(original, read_table("row_check/blocks-" + name), strict=True)):
            assert int(u["index"]) == int(c["index"]) == i and z(u, "a") == z(c, "exact")
            if name == meta["run"]:
                assert z(u, "x") == z(c, "x")
            a.append(z(c, "exact"))
            x.append(z(c, "x"))
            errors.append(z(c, "retained") - a[-1])
            terms.append(errors[-1] * x[-1])
            groups[c["block"]].append(i)
        close(float(meta["matrix_inf"]) * max(map(abs, x)) + max(abs(z(j, "b")) for j in original), d)
        close(math.fsum(map(abs, errors)) / math.fsum(map(abs, a)), r["row_relative_l1"])
        close(math.fsum(map(abs, terms)) / d, r["abs_sum"])
        close(max(map(abs, errors)), r["coefficient_delta"])
        assert max(range(n), key=lambda i: abs(terms[i])) == int(r["biggest_term"])
        for k, ids in groups.items():
            block = slices[name, k]
            assert len(ids) == int(block["ncols"])
            close(math.fsum(abs(errors[i]) for i in ids), block["l1"])
            close(max(abs(errors[i]) for i in ids), block["peak"])
            action = csum([terms[i] for i in ids])
            absolute = math.fsum(abs(terms[i]) for i in ids)
            # Only reconciliation between two summation orders uses this roundoff bound.
            assert abs(action - z(block, "action")) <= 16 * math.ulp(1.0) * len(ids) * absolute
            close(abs(z(block, "action")) / d, block["P"])
            close(absolute / d, block["abs_sum_P"])
            count += 1
        assert max(groups, key=lambda k: float(slices[name, k]["P"])) == r["top_block"]
        close(abs(csum(terms)) / d, r["operator"])
        brute = abs(z(meta, "target") - csum([a[i] * x[i] for i in range(n)])) / d
        assert (brute > GATES["physical"]) == (float(r["dense"]) > GATES["physical"])
        assert (
            abs(float(r["operator"]) - float(r["dense"]))
            <= float(r["retained"]) + float(r["closure"]) + math.ulp(float(r["dense"])) * 4
        )
    assert len(by) == 3 and count == len(slices)
    print(f"Recomputed actions on the failed row for {count} blocks and {len(by)} fits.")


def fields():
    stats = unique("field_trace/functionals", "case pol angle", OUT)
    contributions = unique("field_trace/operators", "run pol angle", OUT)
    seen = set()
    maximum = 0.0
    for (case, p, a), t in stats.items():
        assert float(t["transpose_backward"]) <= GATES["physical"]
        ref = {r["angle"]: r for r in read_table("dense/" + t["lu"]) if r["pol"] == p}
        assert len(ref) == 361

        def field(r):
            return recheck(complex(float(r["real"]), float(r["imag"])))

        base = field(ref[a])
        peak = max(abs(field(r)) for r in ref.values())
        close(peak, t["peak"])
        assert z(t, "reference") == base
        for r in read_table("columns/" + t["lu"]):
            if r["angle"] != a or r["pol"] != p:
                continue
            key = (r["run"], p, a)
            v = contributions[key]
            assert v["case"] == case and key not in seen
            seen.add(key)
            close(peak, v["peak"])
            observed = (field(r) - base) / peak
            close(abs(observed), r["field"])
            close(abs(observed), v["delivered"])
            assert abs(observed - z(v, "delivered")) <= 8 * math.ulp(abs(observed))
            parts = {
                k: z(v, k)
                for k in (
                    "delivered",
                    "projected",
                    "lu",
                    "retained",
                    "operator",
                    "projection_closure",
                    "propagation_closure",
                    "total_closure",
                )
            }
            for k, x in parts.items():
                close(abs(x), v[k])
            assert parts["delivered"] - parts["projected"] == parts["projection_closure"]
            for k, test in (("delivered", "total_closure"), ("projected", "propagation_closure")):
                assert parts[k] - parts["lu"] - parts["retained"] - parts["operator"] == parts[test]
            maximum = max(maximum, abs(parts["total_closure"]))
    assert seen == set(contributions)
    print(f"Checked {len(seen)} field decompositions. Maximum normalized closure {maximum:.4e}.")


def proposals(pilot=False):
    runs = unique("runs", "run", OUT)
    actual = unique("batches", "run index", OUT)
    replays = unique("attempts/replays", "run", OUT)
    batches = unique("attempts/batches", "run batch", OUT)
    cols = unique("attempts/checks", "run pol angle", OUT)
    discarded = unique("attempts/discarded", "run pol angle", OUT) if not pilot else {}
    seen = set()
    rejected = set()
    for k, r in replays.items():
        assert r["field"] == runs[k]["field"] and r["exact_replay"] == "True"
    if not pilot:
        required = {
            f"air{i}t4-{variant}"
            for i in range(1, 11)
            for variant in ("s-auto", "s-qr", "w-auto", "w-qr")
        }
        assert all((a,) in replays for a in required)
    for key, b in batches.items():
        run, ix = key
        original = actual[key]
        assert (run,) in replays and original["pol"] == b["pol"]
        assert original["before"] == original["after"] == b["tolerance"]
        assert original["count"] == b["columns"] and b["start"] == original["start"]
        assert b["miss"] == b["real_failed"] == original["failed_count"]
        retry = int(b["miss"]) > 0
        assert (b["accepted_by_check"] == "True") == (not retry)
        assert (b["attempt_x"] == original["solution"]) == (not retry)
        assert int(original["fallback_columns"]) == (int(b["columns"]) if retry else 0)
        assert float(b["retry_s"]) == float(original["retry_s"])
        if not retry:
            assert b["residual_identical_values"] == "True"
        start = int(b["start"])
        n = int(b["columns"])
        sample = []
        bad = 0
        for i in range(start, start + n):
            k = run, b["pol"], str(i)
            assert k not in seen
            seen.add(k)
            row = cols[k]
            assert row["batch"] == ix
            data = {
                k: float(v)
                for k, v in row.items()
                if k not in ("run", "pol", "batch", "angle", "failed")
            }
            assert all(math.isfinite(v) and v >= 0 for v in data.values())
            assert (
                max(data["retained_physical_bound"], data["internal_combined"], data["sampled"])
                == data["checked"]
            )
            assert data["dimensionless"] <= data["internal_combined"]
            assert data["largest_basis_upper"] <= data["sum_basis_upper"]
            assert data["dominant_basis"] < int(b["previous"]) + int(b["added"])
            assert data["dominant_row"] < int(b["dofs"])
            for t in ("representation", "transport", "closure"):
                assert max(data[t + "_dominant"], data[t + "_inactive"]) <= data[t]
            assert int(row["failed"]) == int(data["checked"] > GATES["physical"])
            bad += int(row["failed"])
            sample.append(row)
            if retry:
                r = discarded[k]
                assert r["failed"] == row["failed"] and r["checked"] == row["checked"]
                assert r["batch"] == ix and (r["lu"],) in replays
                for m, g in (("p", "physical"), ("e", "equilibrated")):
                    v = float(r[m + "_num"]) / float(r[m + "_den"])
                    close(v, r[g])
                    assert (v > GATES[g]) == (float(r[g]) > GATES[g])
                rejected.add(k)
        assert bad == int(b["miss"])
        for name in data:
            if name in b:
                close(max(float(r[name]) for r in sample), b[name])
        if retry:
            x = [discarded[run, b["pol"], str(i)] for i in range(start, start + n)]
            real = [any(float(r[g]) > GATES[g] for g in ("physical", "equilibrated")) for r in x]
            product = [bool(int(r["failed"])) for r in x]
            assert sum(i and not j for i, j in zip(real, product, strict=True)) == int(
                b["missed_by_product"]
            )
            assert sum(j and not i for i, j in zip(real, product, strict=True)) == int(
                b["product_only"]
            )
            for k, g in (("P", "physical"), ("E", "equilibrated")):
                assert sum(float(r[g]) > GATES[g] for r in x) == int(b["trial_" + k + "_miss"])
                assert max(float(r[g]) for r in x) == float(b["trial_" + k])
    assert seen == set(cols) and rejected == set(discarded)
    print(f"Checked {len(seen):,} attempted columns and {len(rejected):,} discarded reconstructions.")


def all_traces():
    row_blocks()
    fields()
    proposals()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Do not disable assertions")
    all_traces()
