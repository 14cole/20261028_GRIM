"""Audit the deliberately conditioned timings independently of ordinary samples."""

from collections import defaultdict
from statistics import median

from rollup import num, pair_value, save, signed
from tables import OUT, read_table, write
from verify import POLS, close, unique

HERE = OUT / "replay"
LABELS = {
    "ordinary": "Ordinary QR, omit → include",
    "support": "Support QR, omit → include",
    "direct": "Direct, omit → include",
    "hitQR": "Include, ordinary → support",
    "missQR": "Omit, ordinary → support",
}
METRICS = "solver_s wall_s cpu_s solver_cpu_s peak_MiB peak_commit_MiB assembly_s factor_s angular_s linear_s op_MiB inv_MiB scratch_peak".split()


def calculate():
    raw = unique("runs", "run", HERE)
    stats = unique("accuracy", "run pol", HERE)
    factors = unique("factors", "run pol", HERE)
    assemblies = defaultdict(list)
    for x in read_table("assemblies", HERE):
        assemblies[x["run"]].append(x)
    groups = defaultdict(list)
    marked = (
        {r["run"]: r["reasons"] for r in read_table("anomalies", HERE)}
        if (HERE / "anomalies.csv").exists()
        else {}
    )
    for p in read_table("pairs", HERE):
        groups[int(p["threads"]), p["contrast"]].append(p)
    assert set(groups) == {(n, k) for n in (1, 4) for k in LABELS}
    rows = []
    for n in (1, 4):
        for contrast in LABELS:
            pairs = sorted(groups[n, contrast], key=lambda x: int(x["repeat"]))
            assert [p["sequence"] for p in pairs] == ["AB", "BA", "AB", "BA"]
            row = dict(threads=n, contrast=contrast, pairs=len(pairs))
            by = {}
            for side in "AB":
                runs = [raw[p["run_" + side],] for p in pairs]
                captures = {r["capture"] for r in runs}
                assert len(captures) == 1
                capture = captures.pop()
                src = raw[capture,]
                row["capture_" + side] = capture
                assert src["profile"] == "capture" and src["variant"].startswith("w-")
                assert all(
                    r["profile"] == "plain"
                    and r["same_field"] == "True"
                    and float(r["observer_s"]) == 0
                    for r in runs
                )
                assert all(
                    r[k] == src[k]
                    for r in runs
                    for k in (
                        "snapshot",
                        "variant",
                        "threads",
                        "width",
                        "order",
                        "field",
                        "draw",
                        "rebuilt",
                        "backend",
                        "max_rank",
                        "support_qr_attempts",
                        "fallback_columns",
                    )
                )
                rebuild = int(src["rebuilt"])
                assert rebuild == int(src["draw"] == "include")
                assert len(assemblies[capture]) == 1 + rebuild
                for metric in ("any_miss", "physical_miss", "equilibrated_miss", "field_miss"):
                    row[metric + "_" + side] = sum(int(stats[capture, pol][metric]) for pol in POLS)
                for k, fk in (
                    ("coefficients", "geometry_coefficients"),
                    ("queries", "geometry_queries"),
                ):
                    ref = sum(int(a[k]) for a in assemblies[capture])
                    for r in runs:
                        amounts = [int(factors[r["run"], pol][fk]) for pol in POLS]
                        if not rebuild:
                            assert amounts[0] == amounts[1]
                        assert ref == (sum(amounts) if rebuild else amounts[0])
                    row[k + "_" + side] = ref
                row["flagged_" + side] = sum(r["run"] in marked for r in runs)
                row["rebuilt_" + side] = sum(int(r["rebuilt"]) for r in runs)
                by[side] = runs
            for k in METRICS:
                if any(r.get(k, "") == "" for runs in by.values() for r in runs):
                    continue
                a, b = ([float(r[k]) for r in by[side]] for side in "AB")
                row[k + "_A"] = median(a)
                row[k + "_B"] = median(b)
                row[k + "_delta"] = median(y - x for x, y in zip(a, b))
                if min(a) > 0:
                    v = [100 * (y / x - 1) for x, y in zip(a, b)]
                    row[k + "_pct"] = median(v)
                    row[k + "_min"] = min(v)
                    row[k + "_max"] = max(v)
                row[k + "_wins"] = sum(y < x for x, y in zip(a, b))
            rows.append(row)
    return rows


def check(emit=False):
    rows = calculate()
    if emit:
        write("conditional_cost", rows, HERE)
    for a, b in zip(rows, read_table("conditional_cost", HERE), strict=True):
        for k, v in a.items():
            if isinstance(v, float):
                close(v, b[k])
            else:
                assert str(v) == b[k]
    print("Verified", len(rows), "conditional comparisons with all 80 timing arms.")
    if emit:
        report(rows)


def report(values):
    doc = [
        "# Cost of a sampled rebuild",
        "",
        "[Interpretation](../REBUILD.md) · [Conditional results](../results/replay/conditional_cost.csv) · [All pairs](../results/replay/pairs.csv) · [Validation draws](../results/replay/draws.csv) · [Original natural draws](../results/replay/sources.csv)",
        "",
        "Each row consists of four distinct alternating pairs. Both draws are recorded from real runs. Include means the initial sample includes row 2842. Each such timing arm rebuilt HH once. Omit means the row was absent and there was no rebuild. This comparison cannot estimate rebuild rates. All cases use the skew P3 coating at 1 GHz and weighted fitting. Four separate measurements for each arm underlie the two medians. Reported changes are medians of paired changes.",
        "",
        "The failure count uses the corresponding instrumented solve and all three gates against identical-mesh LU. Each plain run must reproduce its exact field, variant, recovery path and support attempt count. Solver wall, process wall, process CPU and stage clocks are in seconds. Figures for peak working set and commitment are in MiB.",
        "",
        "| Threads | Change | Failing columns | Solver | Change | Range | Wall | CPU | Working set | Commit |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in values:
        doc.append(
            f"| {r['threads']} | {LABELS[r['contrast']]} | {r['any_miss_A']} → {r['any_miss_B']} | {pair_value(r, 'solver_s')} | {signed(r['solver_s_pct'])} | {signed(r['solver_s_min'])} to {signed(r['solver_s_max'])} | {pair_value(r, 'wall_s')} | {pair_value(r, 'cpu_s')} | {pair_value(r, 'peak_MiB')} | {pair_value(r, 'peak_commit_MiB')} |"
        )
    doc.extend(
        [
            "",
            "## Stages and requested work",
            "",
            "The solver stage clocks overlap. Reassembly and refactorization inside the solve can also appear within the angular or linear clock. The observed extra solver seconds compare the two complete arms. Original joint coefficient work is counted once. A new HH assembly adds a separate set of requests. The [assembly traces](../results/replay/assemblies.csv) come from the numerical captures. A dash marks an absent stage.",
            "",
            "| Threads | Change | Δ solver | Assembly | Factor | Angular | Linear | Coefficients | Queries | Alerts A / B |",
            "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in values:

        def stage(key):
            return pair_value(r, key) if key + "_A" in r else "—"

        doc.append(
            f"| {r['threads']} | {LABELS[r['contrast']]} | {num(r['solver_s_delta'])} | {stage('assembly_s')} | {stage('factor_s')} | {stage('angular_s')} | {stage('linear_s')} | {r['coefficients_A']:,} → {r['coefficients_B']:,} | {r['queries_A']} → {r['queries_B']} | {r['flagged_A']} / {r['flagged_B']} |"
        )
    save("conditional-cost", doc)


if __name__ == "__main__":
    check(True)
