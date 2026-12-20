"""A posteriori controls on sampling, validation draws, version changes, correction and storage."""

from collections import defaultdict, Counter
from statistics import median
import json
import numpy as np

from tables import read_table, write
from columns import fields
from config import PHASE4, FIELD, LIMIT, POL
from audit import ranges


def diagnostics(runs, acc, factors, events):
    before = defaultdict(list)
    for x in read_table("refinements"):
        checks = json.loads(x["before"])
        if checks is None:
            continue
        assert int(x["count"]) == len(checks)
        peak = max(checks)
        misses = sum(v > LIMIT for v in checks)
        assert (x["corrected"] == "True") == (misses > 0)
        before[x["run"], x["pol"], x["sheet"]].append((x, peak, misses))
    report = []
    for (name, pol, sheet), x in sorted(before.items()):
        num = sum(int(v["count"]) for v, _, n in x if n)
        f = factors[name, pol]
        observed = f.get(
            ("sheet_" if sheet == "True" else "retained_") + "corrected_columns"
        )
        assert num == int(observed or 0), (name, pol, num, observed)
        rr = runs[name]
        if not num:
            continue
        tag = "sheet_" if sheet == "True" else "retained_"
        report.append(
            dict(
                run=name,
                pol=pol,
                case=rr["case"],
                threads=rr["threads"],
                fit=rr["mode"],
                rhs=rr["rhs"],
                sheet=sheet,
                checked_calls=len(x),
                checked_columns=sum(int(v["count"]) for v, _, _ in x),
                trigger_columns=sum(m for _, _, m in x),
                corrected_calls=sum(bool(n) for _, _, n in x),
                corrected_columns=num,
                corrected_widths=[int(v["count"]) for v, _, n in x if n],
                max_before=max(p for _, p, _ in x),
                max_after=f[tag + "checked_error"],
                checked_s=sum(float(v["seconds"]) for v, _, _ in x),
                corrected_s=sum(float(v["seconds"]) for v, _, n in x if n),
                numerical_miss=acc.get((name, pol), {}).get("backward_miss"),
                field_miss=acc.get((name, pol), {}).get("field_miss"),
            )
        )
    write("correction_batches", report)
    print(len(report), "corrected channels")
    changes = []
    for key, batches in sorted(events.items()):
        name, pol = key
        if (
            not any(r["before"] != r["after"] for r in batches)
            and len({v["after"] for v in batches}) < 2
        ):
            continue
        for b in batches:
            changes.append(
                {
                    k: b[k]
                    for k in "run pol index start_angle count factor before after accepted_batches fallback_batches fallback_columns basis_restarts retained native_checks failed_count solved_columns".split()
                }
            )
    write(
        "generation_changes",
        changes,
        columns="run pol index start_angle count factor before after accepted_batches fallback_batches fallback_columns basis_restarts retained native_checks failed_count solved_columns".split(),
    )
    print(len(changes), "batches on channels with a version change")


def footprint(runs):
    reports = []
    stats = defaultdict(list)
    for v in read_table("forecast"):
        if not v.get("operator_forecast_bytes"):
            continue
        r = runs[v["run"]]
        if r["profile"] != "plain":
            continue
        for typ in ("operator", "inverse"):
            scale = float(v[typ + "_forecast_bytes"])
            observed = float(v[typ + "_actual_bytes"])
            if scale <= 0:
                continue
            reports.append(
                dict(
                    run=v["run"],
                    pol=v["pol"],
                    arm=r["arm"],
                    mode=r["mode"],
                    case=r["case"],
                    budget=r["threads"],
                    freq=r["freq"],
                    component=typ,
                    predicted_MiB=scale / 2**20,
                    observed_MiB=observed / 2**20,
                    ratio=observed / scale,
                    discount=v["forecast_discount_applied"],
                )
            )
    for v in runs.values():
        if v["profile"] != "plain" or not v.get("forecast_MiB"):
            continue
        stats[v["key"], v["arm"], v["mode"], v["threads"], v["freq"]].append(v)
    rows = []
    for ident, obs in sorted(stats.items()):
        r = obs[0]
        rec = dict(
            key=ident[0],
            arm=ident[1],
            mode=ident[2],
            threads=ident[3],
            freq=ident[4],
            backend=r["backend"],
            case=r["case"],
            observations=len(obs),
            runs=[v["run"] for v in obs],
        )
        direct = all(v.get("peak_MiB") for v in obs)
        for k in (
            "forecast_MiB",
            "peak_MiB",
            "peak_commit_MiB",
            "sampled_peak_MiB",
            "op_MiB",
            "inv_MiB",
            "storage_MiB",
            "live_checks",
            "mapped_bytes",
            "scratch_peak",
        ):
            a = [float(v[k]) for v in obs if v.get(k)]
            if a:
                rec[k] = median(a)
                rec[k + "_min"] = min(a)
                rec[k + "_max"] = max(a)
        if direct:
            rec["peak_vs_plan"] = median(
                float(v["peak_MiB"]) / float(v["forecast_MiB"]) for v in obs
            )
            rec["commit_vs_plan"] = median(
                float(v["peak_commit_MiB"]) / float(v["forecast_MiB"]) for v in obs
            )
        if rec.get("storage_MiB") is not None:
            rec["payload_vs_plan"] = rec["storage_MiB"] / rec["forecast_MiB"]
        rows.append(rec)
    write("timing/observed_memory", rows)
    write("timing/component_memory", reports, zipped=True)


def stress(runs, acc, factors, events):
    extra = []
    signatures = []
    archive = {
        r["run"]: r
        for r in read_table("runs", PHASE4 / "windows-qr-9031e3af" / "results")
        if r["run"]
        in [
            "coatHighN88P3-w-qr",
            "coatHighN88P3-w-auto",
            "coatHighN96P3-w-qr",
            "coatSkewP3-w-qr",
        ]
    }
    tasks = {
        "full046": "full046",
        "full053": "full053",
        "full005": "full005",
        "full032": "full032",
        "nested100t4": "nested100t4",
        "nested100t1": "nested100t1",
    }
    for k, r in runs.items():
        if r["profile"] != "capture" or (k, "VV") not in acc:
            continue
        key = r["key"]
        root = tasks.get(key)
        if key.startswith(("prior46", "rep46", "edge46")):
            root = "full046"
        if key.startswith("rep53") or key == "prev53":
            root = "full053"
        if key.startswith(("s5v", "omit", "include", "version")) or key in (
            "prev5",
            "late36",
        ):
            root = "full005"
        if key.startswith(("s32v", "boundary")):
            root = "full032"
        if key.startswith(("s100v", "vv")):
            root = "nested100t" + r["threads"]
        if not root:
            continue
        code = r["mode"][0]
        anchor = root + "-" + r["arm"] + code
        if (anchor, "VV") not in acc:
            continue
        for j, pol in enumerate(POL):
            hist, now = acc[anchor, pol], acc[k, pol]
            assert hist["mesh"] == now["mesh"] and hist["case"] == now["case"], (
                anchor,
                k,
                pol,
            )
            field0 = fields(anchor)[:, j]
            start = int(now["first"])
            stop = int(now["last"]) + 1
            peak = float(hist["peak"])
            y = fields(now["lu"])[:, j]
            x = fields(k)[:, j]
            prev = fields(hist["lu"])[start:stop, j]
            delta = abs(x - field0[start:stop]) / peak
            equ = abs(x - y) / peak
            change = abs(y - prev) / peak
            assert len(x) == stop - start
            f = factors[k, pol]
            batches = events[k, pol]
            target = 2842 if root == "full005" and pol == "HH" else None
            samples = [json.loads(b["hm_rows"] or "[]") for b in batches]
            dense_mask = ranges([start + i for i, z in enumerate(equ) if z > FIELD])
            old_name = {
                "full046": "coatHighN88P3-w-qr",
                "full053": "coatHighN96P3-w-qr",
                "full005": "coatSkewP3-w-qr",
            }.get(root)
            old = (
                archive[old_name]["field"]
                if old_name and code == "w" and start == 0 and stop == 361
                else None
            )
            row = dict(
                run=k,
                anchor=anchor,
                case=r["case"],
                threads=r["threads"],
                fit=code,
                arm=r["arm"],
                pol=pol,
                rhs=r["rhs"],
                width=r["width"],
                first=start,
                last=stop - 1,
                seed=r["seed"],
                actual_seed=f["validation_seed"],
                first_batch_final_sample_size=len(samples[0]),
                tracked_row=target,
                contains_row_after_first=target in samples[0]
                if target is not None
                else None,
                contains_row_final=target in samples[-1]
                if target is not None
                else None,
                field_digest=r["field_hash"],
                same_as_full=bool(np.array_equal(x, field0[start:stop])),
                same_as_old_Q_digest=r["field_hash"] == old if old else None,
                delta_vs_full=max(delta),
                reference_delta=max(change),
                physical_miss=now["physical_miss"],
                equilibrated_miss=now["equilibrated_miss"],
                field_miss=now["field_miss"],
                physical_mask=now["physical_mask"],
                equilibrated_mask=now["equilibrated_mask"],
                field_mask=now["field_mask"],
                full_scale_mask=dense_mask,
                full_scale_miss=int(sum(equ > FIELD)),
                max_full_scale=max(equ),
                max_full_angle=start + int(equ.argmax()),
                fallback=f["fallback_columns"],
                accepted_batches=f["accepted_batches"],
                corrected=f["retained_corrected_columns"],
                versions=[b["after"] for b in batches],
                start_version=batches[0]["before"],
                distinct_returned_versions=len({b["after"] for b in batches}),
                version_changes=sum(b["before"] != b["after"] for b in batches),
                refit=f["tightened_operator_tolerance"],
                coefficient_requests=f["geometry_coefficients"],
                operator_rank=f["max_rank"],
            )
            if root == "full046" and pol == "VV" and start <= 295 < stop:
                row["at295"] = equ[295 - start]
            extra.append(row)
    write("robustness", extra)
    for tag, base in (("rep46", "full046"), ("rep53", "full053")):
        subset = [
            r
            for r in extra
            if (r["run"].startswith(tag) or r["run"].startswith(base + "-"))
            and r["rhs"] == "auto"
            and r["fit"] == "w"
        ]
        pile = defaultdict(list)
        for r in subset:
            pile[r["threads"], r["arm"], r["pol"]].append(r)
        for (t, arm, pol), rows in sorted(pile.items()):
            x = rows[0]
            values = [float(r["at295"]) for r in rows if r.get("at295") is not None]
            signatures.append(
                dict(
                    geometry=x["case"],
                    threads=t,
                    arm=arm,
                    pol=pol,
                    repeats=len(rows),
                    actual_seeds=len({r["actual_seed"] for r in rows}),
                    unique_full_field_hashes=len({r["field_digest"] for r in rows}),
                    earlier_Q_hash_count=sum(
                        int(v["same_as_old_Q_digest"]) for v in rows
                    ),
                    max_channel_change=max(v["delta_vs_full"] for v in rows),
                    max_reference_change=max(v["reference_delta"] for v in rows),
                    field_counts=dict(Counter(v["field_miss"] for v in rows)),
                    equilibrated_counts=dict(
                        Counter(v["equilibrated_miss"] for v in rows)
                    ),
                    n295=len(values),
                    over_at_295=sum(a > FIELD for a in values),
                    minimum_295=min(values, default=None),
                    maximum_295=max(values, default=None),
                )
            )
    write("repeatability", signatures)
    print(
        len(extra), "draw and boundary checks", len(signatures), "repeatability strata"
    )


def main():
    runs = {r["run"]: r for r in read_table("runs")}
    acc = {(r["run"], r["pol"]): r for r in read_table("accuracy")}
    factors = {(r["run"], r["pol"]): r for r in read_table("factors")}
    data = defaultdict(list)
    for b in read_table("batches"):
        data[b["run"], b["pol"]].append(b)
    diagnostics(runs, acc, factors, data)
    footprint(runs)
    stress(runs, acc, factors, data)


if __name__ == "__main__":
    main()
