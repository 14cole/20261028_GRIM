"""Recompute every discarded versus dense and discarded versus retry field metric."""

from collections import defaultdict

from rollup import fmt, save
from tables import OUT, read_table, write
from verify import GATES, close, recheck, unique


def value(x):
    return recheck(complex(float(x["real"]), float(x["imag"])))


def check(emit=False):
    runs = unique("runs", "run", OUT)
    captures = unique("batches", "run index", OUT)
    b = unique("attempts/batches", "run batch", OUT)
    trials = unique("attempts/discarded", "run angle", OUT)
    projected = unique("attempts/projection", "run", OUT)
    observed = defaultdict(list)
    for x in read_table("attempts/projected_fields"):
        observed[x["run"]].append(x)
    missing = {k for k, index in b if int(b[k, index]["miss"])}
    assert set(observed) == missing == {k for (k,) in projected}
    assert len(observed) == 6 and len(trials) == 6 * 256
    totals = []
    for k, values in observed.items():
        record = projected[k,]
        ref = record["reference"]
        native = b[k, "2"]
        c = captures[k, "2"]
        assert native["pol"] == c["pol"] == "HH" and int(native["miss"]) > 0
        assert record["verified_projection"] == "True" and record["trial"] == native["attempt_x"]
        assert record["snapshot"] == runs[k,]["snapshot"] == runs[ref,]["snapshot"]
        assert c["solution"] == record["delivered"] and record["trial"] != c["solution"]
        assert c["mesh"] == record["mesh"] and c["rhs"] == record["rhs"]
        assert record["dofs"] == c["n"] == native["dofs"]
        assert c["before"] == native["tolerance"] == c["after"]
        dense = [value(a) for a in read_table("dense/" + ref) if a["pol"] == "HH"]
        delivered = [
            value(a) for a in read_table("columns/" + ref) if a["run"] == k and a["pol"] == "HH"
        ]
        assert len(dense) == len(delivered) == 361
        peak = max(map(abs, dense))
        close(peak, record["reference_peak"])
        assert int(record["columns"]) == len(values) == 256
        assert "u" in record["cached_loads"].split()
        for key, target in [
            ("fresh_retry", delivered),
            ("gauss_retry", delivered),
            ("fresh_trial", list(map(value, values))),
        ]:
            secondary = [recheck(complex(float(t[key + "_re"]), float(t[key + "_im"]))) for t in values]
            close(max(abs(e - target[i]) for i, e in enumerate(secondary)) / peak, record[key + "_gap"])
        union = 0
        for i, r in enumerate(values):
            assert (
                r["batch"] == "2"
                and r["pol"] == "HH"
                and int(r["angle"]) == i
                and r["reference"] == ref
            )
            z = value(r)
            f = abs(z - dense[i]) / peak
            close(f, r["field"])
            close(abs(delivered[i] - dense[i]) / peak, r["retry_field"])
            close(abs(z - delivered[i]) / peak, r["change"])
            bad = f > GATES["field"]
            assert int(r["miss"]) == int(bad)
            residual = trials[k, str(i)]
            assert residual["lu"] == ref
            union += int(
                bad or any(float(residual[g]) > GATES[g] for g in ("physical", "equilibrated"))
            )
        worst = max(values, key=lambda t: float(t["field"]))
        assert int(worst["angle"]) == int(record["peak_angle"])
        for f, metric in [
            ("field", "max_trial"),
            ("retry_field", "max_retry"),
            ("change", "max_change"),
        ]:
            close(max(float(t[f]) for t in values), record[metric])
        assert sum(int(v["miss"]) for v in values) == int(record["trial_misses"])
        totals.append(
            dict(
                run=k,
                solver_rejections=int(native["miss"]),
                trial_P=float(native["trial_P"]),
                trial_E=float(native["trial_E"]),
                trial_F=float(record["max_trial"]),
                retry_F=float(record["max_retry"]),
                field_change=float(record["max_change"]),
                trial_union=union,
            )
        )
    if emit:
        write("attempts/offline_audit", totals)
        doc = [
            "# Offline projection of discarded HH batches",
            "",
            "[Interpretation](../AIRFOIL.md) · [Method](../METHOD.md) · [Trial comparison](../results/attempts/discarded.csv.gz) · [Projected fields](../results/attempts/projected_fields.csv.gz) · [Hashes](../results/attempts/projection.csv)",
            "",
            "Each row covers the first 256 HH directions. The original solver rejected the trial and retried the whole batch. The offline diagnostic rebuilds the incident and observation maps, requires the original mesh, exact RHS and exact field of the delivered retry, then projects the saved discarded coefficients independently. F uses the full 361-angle dense HH peak. Δ is the largest absolute difference of the two complex fields divided by that peak. The last column counts trial columns failing any dense audit. No discarded result enters a solve or timing.",
            "",
            "| Run | Native misses | Trial P | Trial E | Trial F | Retry F | Δ | Dense misses |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in totals:
            metrics = " | ".join(
                fmt(r[k], 5) for k in ("trial_P", "trial_E", "trial_F", "retry_F", "field_change")
            )
            doc.append(f"| {r['run']} | {r['solver_rejections']} | {metrics} | {r['trial_union']} |")
        save("discarded-fields", doc)
    else:
        for original, derived in zip(read_table("attempts/offline_audit"), totals, strict=True):
            assert original == {k: str(v) for k, v in derived.items()}
    print(
        "Verified discarded and retried fields",
        len(trials),
        "columns",
        sum(r["trial_union"] for r in totals),
        "discarded over the dense limits",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    check(True)
