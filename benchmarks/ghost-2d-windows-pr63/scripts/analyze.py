"""Rebuild benchmark tables from the four raw Windows runs. B minus A is the sign convention."""

import json
from statistics import mean

from audit_summary import review, table
from common import ROOT, load, write
from validate import compare, extract

NAMES = ["A1", "B1", "B2", "A2"]


def diff(a, b):
    return 100 * (b - a) / a


def stats(values):
    a1, b1, b2, a2 = values
    a = mean([a1, a2])
    b = mean([b1, b2])
    return dict(
        A1=a1,
        B1=b1,
        B2=b2,
        A2=a2,
        mean_A=a,
        mean_B=b,
        change=b - a,
        percent=diff(a, b),
        change1=b1 - a1,
        percent1=diff(a1, b1),
        change2=b2 - a2,
        percent2=diff(a2, b2),
        repeat_A=abs(a1 - a2),
        repeat_B=abs(b1 - b2),
        spread_A_pct=100 * abs(a1 - a2) / a,
        spread_B_pct=100 * abs(b1 - b2) / b,
    )


def analyze():
    review()
    rows = []
    raw = {}
    runs = []
    for name in NAMES:
        out = ROOT / name
        info = load(out / "process.json")
        assert info == load(out / "done.json")
        assert info["hashes"] == load(ROOT / "A1" / "process.json")["hashes"]
        assert info["power_overlay"] == info["power_overlay_end"]
        d = extract(out)
        assert d["count"] == 7220
        raw[name] = d
        freqs = d["rows"]
        rows.extend(freqs)
        runner = load(out / "runner.json")
        after = load(out / "atexit.json")
        assert info["peak_bytes"] >= after["mem"]["peak_wset"] >= runner["mem"]["peak_wset"]
        assert sum(r["seconds"] for r in freqs) <= runner["driver_seconds"] <= info["seconds"]
        runs.append(
            dict(
                run=name,
                start=info["start"],
                end=info["end"],
                seconds=info["seconds"],
                driver_s=runner["driver_seconds"],
                assembly_s=d["assembly"],
                factorization_s=sum(x["stages"]["factorization"] for x in freqs),
                other_s=info["seconds"] - d["assembly"],
                peak_MiB=info["peak_MiB"],
                cpu_s=info["cpu_seconds"],
                background_pct=info["other_cpu_percent"],
                sampled_MiB=info["sampled_MiB"],
                min_available_MiB=info["min_available_MiB"],
                samples=info["samples"],
                power_overlay=info["power_overlay"],
                fields=d["count"],
                field_hash=d["sha256"],
            )
        )
    for prev, nxt in zip(runs, runs[1:]):
        assert prev["end"] < nxt["start"]
    assert len(set(r["power_overlay"] for r in runs)) == 1
    for k in ("env", "hashes", "cpu_count"):
        assert all(
            load(ROOT / n / "done.json")[k] == load(ROOT / "A1" / "done.json")[k] for n in NAMES
        )
    for k in ("runner_sha256", "blas", "geometry_sha256", "sha256", "affinity", "env", "exe"):
        assert all(
            load(ROOT / n / "native.json")[k] == load(ROOT / "A1" / "native.json")[k] for n in NAMES
        )
    cmp = compare(ROOT, ["A1", "B1", "A2", "B2"], "field_checks.csv")
    assert len(cmp) == 120
    metrics = [
        "seconds",
        "driver_s",
        "assembly_s",
        "factorization_s",
        "other_s",
        "peak_MiB",
        "cpu_s",
    ]
    summary = {key: stats([r[key] for r in runs]) for key in metrics}
    means = []
    for f in range(1, 11):
        group = [r for r in rows if r["GHz"] == f]
        assert [r["run"] for r in group] == NAMES
        assert all(len({r[key] for r in group}) == 1 for key in ("panels", "dofs", "backend"))
        data = dict(GHz=f, panels=group[0]["panels"], dofs=group[0]["dofs"])
        for key in ("seconds", "assembly_s", "factorization_s", "sampled_MiB"):
            for k, v in stats([r[key] for r in group]).items():
                data[key + "_" + k] = v
        means.append(data)
    stages = sorted(set().union(*(set(r["stages"]) for r in rows)))
    stage_stats = [
        dict(
            stage=s, **stats([sum(r["stages"].get(s, 0.0) for r in raw[n]["rows"]) for n in NAMES])
        )
        for s in stages
    ]

    def alerts(r):
        return (
            not r["quality_pass"]
            or any(r["fallback"])
            or r["batch_recovery"]
            or any(
                h.get("fallback_batches") or h.get("fallback_columns")
                for pol in r["rhs"].values()
                for h in pol
            )
        )

    details = dict(
        max_absolute=max(x["absolute"] for x in cmp),
        max_normalized=max(x["relative"] for x in cmp),
        bitwise=all(x["bitwise"] for x in cmp),
        exact=all(x["exact"] for x in cmp),
        min_reference_peak=min(x["reference_peak"] for x in cmp),
        max_residual=max(r["residual"] for r in rows),
        max_sampled_row=max(r["sampled_row_error"] for r in rows),
        max_sampled_backward=max(r["sampled_backward_error"] for r in rows),
        warnings=sorted(set(v for r in rows for v in r["warnings"])),
        alerts=[(r["run"], r["GHz"]) for r in rows if alerts(r)],
        stderr={n: (ROOT / n / "stderr.txt").read_text(encoding="utf-8").strip() for n in NAMES},
        shared_targets=sorted(set(v for r in rows for v in r["shared_targets"])),
        factorizations=sorted(set(x["factorizations"] for r in rows for x in r["factors"])),
        gmres_columns=sum(x["gmres_columns"] for r in rows for x in r["factors"]),
        rhs_batches=sorted(set(x["rhs_batches"] for r in rows for x in r["factors"])),
    )
    table(ROOT / "runs.csv", runs)
    table(ROOT / "frequency.csv", means)
    table(ROOT / "stages.csv", stage_stats)
    table(
        ROOT / "timings.csv",
        [
            {k: v for k, v in r.items() if k not in ("rhs", "factors", "calls", "stages")}
            for r in rows
        ],
    )
    table(ROOT / "paired.csv", [dict(metric=k, **v) for k, v in summary.items()])
    write(
        ROOT / "analysis.json",
        dict(metrics=summary, diagnostics=details, runs=runs, frequency=means, stages=stage_stats),
    )
    print(json.dumps(dict(metrics=summary, diagnostics=details), indent=2))


if __name__ == "__main__":
    analyze()
