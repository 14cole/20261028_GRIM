"""Pair the complete clean runs. No removal of pauses, fallback or background outliers."""

import argparse
import csv
import math
import statistics as st
from collections import defaultdict
from datetime import datetime

import numpy as np

from config import FIELD, RAW, ROOT, read
from extract import fields, reduce_runs
from tables import OUT, read_table, write

NAMES = """wall_s solver_s cpu_s solver_cpu_s peak_MiB peak_commit_MiB peak_private_sample_MiB assembly_s hmatrix_s operators_s factor_s angular_s linear_s condition_s excitation_s projection_s setup_s shutdown_s op_MiB inv_MiB storage_MiB forecast_MiB max_rank inv_rank coefficients queries support_qr_attempts support_rows_skipped solved_columns fallback_batches fallback_columns gmres_columns sheet_corrected_columns refinement_steps scratch_peak scratch_final cpu_cores other_pct free_low_MiB""".split()
RATIO = "wall_s solver_s cpu_s solver_cpu_s peak_MiB peak_commit_MiB assembly_s angular_s".split()
KEYS = "phase group key contrast case freq degree threads order width".split()


def base(row, names):
    return {k: row[k] for k in names}


def compare(rows):
    ordered = sorted(rows, key=lambda x: x["start"])
    bypair = defaultdict(dict)
    groups = defaultdict(list)
    loc = {}
    for i, r in enumerate(ordered):
        assert r["profile"] == "plain" and float(r["observer_s"]) == 0
        assert r["side"] not in bypair[r["pair"]]
        bypair[r["pair"]][r["side"]] = r
        loc[r["run"]] = i
    pairs = []
    for key, x in bypair.items():
        a, b = x["A"], x["B"]
        seq = a["sequence"]
        assert seq in ("AB", "BA")
        first, last = [x[side] for side in seq]
        lo, hi = [loc[r["run"]] for r in (first, last)]
        assert hi == lo + 1 and first["end"] <= last["start"]
        delta = (
            datetime.fromisoformat(last["start"]) - datetime.fromisoformat(first["end"])
        ).total_seconds()
        labels = KEYS + "pair repeat sequence".split()
        assert all(a[k] == b[k] for k in labels + "input snapshot dofs panels".split())
        result = dict(
            **base(a, labels),
            run_A=a["run"],
            run_B=b["run"],
            control=a["variant"],
            candidate=b["variant"],
            gap_s=delta,
            same_field_A=a["same_field"],
            same_field_B=b["same_field"],
            backend_A=a["backend"],
            backend_B=b["backend"],
        )
        for k in NAMES:
            if a.get(k) in (None, "") or b.get(k) in (None, ""):
                continue
            u, v = float(a[k]), float(b[k])
            assert math.isfinite(u) and math.isfinite(v)
            result.update({k + "_A": u, k + "_B": v, k + "_delta": v - u})
            if u > 0:
                result[k + "_pct"] = 100 * (v / u - 1)
        pairs.append(result)
        groups[a["phase"], a["group"]].append(result)
    summaries = []
    for group in sorted(groups):
        x = sorted(groups[group], key=lambda r: int(r["repeat"]))
        n = len(x)
        assert n >= 4 and n % 2 == 0 and [r["sequence"] for r in x] == ["AB", "BA"] * (n // 2)
        assert [int(r["repeat"]) for r in x] == list(range(1, n + 1))
        for k in KEYS + ["control", "candidate"]:
            assert len({r[k] for r in x}) == 1
        s = dict(
            **base(x[0], KEYS + ["control", "candidate"]),
            pairs=n,
            AB=n // 2,
            BA=n // 2,
            wall_wins=sum(r["wall_s_delta"] < 0 for r in x),
            solver_wins=sum(r["solver_s_delta"] < 0 for r in x),
            cpu_wins=sum(r["cpu_s_delta"] < 0 for r in x),
            max_gap_s=max(r["gap_s"] for r in x),
            field_matches=sum(str(r["same_field_" + z]) == "True" for r in x for z in "AB"),
        )
        for k in NAMES:
            if any(k + "_A" not in r for r in x):
                continue
            for z in ("A", "B", "delta"):
                vals = [r[k + "_" + z] for r in x]
                s[k + "_" + z] = st.median(vals)
                if k in RATIO:
                    s[k + "_" + z + "_mean"] = st.fmean(vals)
            if all(k + "_pct" in r for r in x):
                pct = [r[k + "_pct"] for r in x]
                s[k + "_pct"] = st.median(pct)
                if k in RATIO:
                    s[k + "_pct_means"] = 100 * (s[k + "_B_mean"] / s[k + "_A_mean"] - 1)
                    s[k + "_min"] = min(pct)
                    s[k + "_max"] = max(pct)
                    for seq in ("AB", "BA"):
                        s[k + "_pct_" + seq] = st.median(
                            r[k + "_pct"] for r in x if r["sequence"] == seq
                        )
        summaries.append(s)
    return pairs, summaries


def inspect(rows, out):
    reference = defaultdict(list)
    for v in rows:
        reference[v["phase"], v["group"], v["side"]].append(v)
    flagged = []
    change = []
    detail = []
    for v in rows:
        key = v["phase"], v["group"], v["side"]
        reasons = []
        for name, limit in (("flat_s", 0.5), ("max_sample_gap_s", 0.5), ("other_pct", 25)):
            if float(v[name]) >= limit:
                reasons.append(name)
        hashes = [w["field"] for w in reference[key]]
        own = read(RAW / v["capture"] / "worker.json")
        a = fields(v["run"])
        u = fields(v["capture"])
        ref = fields(v["ref"])
        assert np.array_equal(a, u) == (str(v["same_field"]) == "True")
        e = abs(a - ref) / abs(ref).max(0)
        f = abs(a - u) / abs(ref).max(0)
        if str(v["same_field"]) != "True":
            reasons.append("field_hash")
            for i, p in enumerate(("VV", "HH")):
                for j, angle in enumerate(read(RAW / v["run"] / "input.json")["angles"]):
                    detail.append(
                        dict(
                            run=v["run"],
                            capture=v["capture"],
                            pol=p,
                            position=j,
                            angle=angle,
                            real=a[j, i].real,
                            imag=a[j, i].imag,
                            field=e[j, i],
                            delta_from_capture=f[j, i],
                        )
                    )
        assert np.isfinite(e).all() and np.isfinite(f).all()
        change.append(
            dict(
                run=v["run"],
                capture=v["capture"],
                ref=v["ref"],
                same_field=v["same_field"],
                hashes_in_cell=len(set(hashes)),
                VV_peak=e[:, 0].max(),
                HH_peak=e[:, 1].max(),
                VV_missed=sum(e[:, 0] > FIELD),
                HH_missed=sum(e[:, 1] > FIELD),
                delta=f.max(),
            )
        )
        counts = 0
        for k in ("fallback_batches", "fallback_columns", "solved_columns", "accepted_batches"):
            expected = sum(r[k] for r in own["batches"])
            if int(v[k]) != expected:
                counts += 1
        if counts:
            reasons.append("angular_path")
        stats = {}
        for k in (
            "wall_s",
            "solver_s",
            "cpu_s",
            "peak_MiB",
            "peak_commit_MiB",
            "angular_s",
            "assembly_s",
            "factor_s",
        ):
            if v.get(k) in ("", None):
                continue
            med = st.median(float(r[k]) for r in reference[key])
            mad = st.median(abs(float(r[k]) - med) for r in reference[key])
            if med > 0:
                delta = float(v[k]) - med
                stats[k + "_from_median"] = 100 * delta / med
                threshold = (
                    0.10
                    if k in ("wall_s", "solver_s", "cpu_s", "peak_MiB", "peak_commit_MiB")
                    else 0.25
                )
                if abs(delta) > max(threshold * med, 4 * mad):
                    reasons.append(k)
        if reasons:
            flagged.append(
                dict(
                    run=v["run"],
                    pair=v["pair"],
                    phase=v["phase"],
                    side=v["side"],
                    control=v["capture"],
                    reasons=" ".join(reasons),
                    wall_s=v["wall_s"],
                    flat_s=v["flat_s"],
                    low_s=v["low_s"],
                    other_pct=v["other_pct"],
                    max_sample_gap_s=v["max_sample_gap_s"],
                    **stats,
                )
            )
    write("timed_fields", change, out)
    write("timed_differences", detail, out, zipped=True)
    write("anomalies", flagged, out)

    def samples():
        for a in flagged:
            with (RAW / a["run"] / "samples.csv").open(encoding="utf8", newline="") as fp:
                for x in csv.DictReader(fp):
                    yield dict(run=a["run"], **x)

    if flagged:
        write(
            "anomaly_samples",
            samples(),
            out,
            True,
            columns="run offset_s cpu_s rss private peak_rss peak_commit faults read_bytes write_bytes threads host_busy_s available scratch_bytes".split(),
        )
    print("flags", len(flagged), "changed fields", sum(str(r["same_field"]) != "True" for r in change))


def run(rows, out):
    pairs, stats = compare(rows)
    assert len(pairs) * 2 == len(rows)
    write("pairs", pairs, out)
    write("contrasts", stats, out)
    inspect(rows, out)
    print(len(pairs), "pairs in", len(stats), "cells")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("blocks", nargs="*")
    args = p.parse_args()
    if args.blocks:
        rows = []
        for s in args.blocks:
            t, _ = reduce_runs(read(ROOT / "plans" / (s + ".json")))
            for r in t["runs"]:
                r["input"] = (r["case"], r["order"], r["degree"], r["freq"])
                rows.append(r)
        dest = RAW / "paired-preview" / args.blocks[0]
        write("runs", rows, dest)
    else:
        rows = [r for r in read_table("runs") if r["profile"] == "plain"]
        dest = OUT
    run(rows, dest)
