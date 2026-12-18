"""Link rejected and accepted airfoil trial diagnostics to the actual delivered vectors."""

from collections import defaultdict

from rollup import fmt, save
from tables import OUT, read_table, write
from transitions import display
from verify import GATES, unique


def reductions():
    refs = unique("accuracy", "run pol", OUT)
    batch = unique("attempts/batches", "run batch", OUT)
    lookup = unique("attempts/checks", "run pol angle", OUT)
    orig = unique("batches", "run index", OUT)
    dense = defaultdict(list)
    for t in read_table("attempts/discarded"):
        dense[t["run"], t["batch"]].append(t)
    points = []
    queue = []
    rejected = []
    for freq in range(1, 11):
        key = f"air{freq}t4"
        for mode in ("s-auto", "s-qr", "w-auto", "w-qr"):
            name = key + "-" + mode
            for p in ("VV", "HH"):
                r = refs[name, p]
                peak = int(float(r["relative_L2_angle"]))
                xx = lookup.get((name, p, str(peak)))
                parent = next(
                    j
                    for j in range(4)
                    if (b := orig[name, str(j)])["pol"] == p
                    and int(b["start"]) <= peak < int(b["start"]) + int(b["count"])
                )
                b = orig[name, str(parent)]
                terminal = (
                    "retry"
                    if int(b["fallback_columns"])
                    else "suspended"
                    if int(b["suspended_batches"])
                    else "accepted"
                    if int(b["accepted_batches"])
                    else "direct"
                )
                relevant = xx is not None and terminal == "accepted"
                assert not relevant or int(xx["batch"]) == parent
                record = dict(
                    run=name,
                    freq=freq,
                    variant=mode,
                    pol=p,
                    angle=peak,
                    index=parent,
                    delivered=terminal,
                    relative_L2=r["relative_L2"],
                    requested=int(b["count"]),
                    solved=int(b["solved_columns"]),
                )
                if relevant:
                    for k in (
                        "representation",
                        "representation_inactive",
                        "transport",
                        "closure",
                        "internal_combined",
                        "retained_physical",
                        "sampled",
                        "checked",
                        "dominant_row",
                        "dominant_row_unexcited",
                        "largest_weight",
                        "largest_basis_upper",
                        "sum_basis_upper",
                        "weight_of_dominant",
                    ):
                        record[k] = xx[k]
                points.append(record)
            for idx in map(str, range(4)):
                pair = name, idx
                if pair not in batch:
                    assert int(orig[pair]["native_checks"]) == 0
                    continue
                entry = batch[pair]
                assert int(orig[pair]["native_checks"]) == 1
                start = int(entry["start"])
                channel = entry["pol"]
                tested = [
                    lookup[name, channel, str(i)] for i in range(start, start + int(entry["columns"]))
                ]
                worst = max(tested, key=lambda v: float(v["checked"]))
                selected = [t for t in tested if t["failed"] == "1"]
                z = dict(
                    run=name,
                    freq=freq,
                    variant=mode,
                    pol=channel,
                    batch=idx,
                    start=start,
                    rank=entry["added"],
                    previous=entry["previous"],
                    width=entry["columns"],
                    failed=len(selected),
                    failed_angles=display(v["angle"] for v in selected),
                    angle=worst["angle"],
                    peak_checked=entry["checked"],
                    max_sample=entry["sampled"],
                    max_physical=entry["retained_physical_bound"],
                    max_dim=entry["dimensionless"],
                    max_rep=entry["representation"],
                    max_inactive=entry["representation_inactive"],
                    max_transport=entry["transport"],
                    max_closure=entry["closure"],
                    max_weight=entry["largest_weight"],
                    retry=entry["retry_s"],
                )
                for k, v in worst.items():
                    if k not in z and k != "failed":
                        z[k + "_at_peak"] = v
                queue.append(z)
                if selected:
                    group = dense[pair]
                    assert len(group) == int(entry["columns"])
                    misses = [
                        v
                        for v in group
                        if any(float(v[k]) > GATES[k] for k in ("physical", "equilibrated"))
                    ]
                    missed = [v for v in misses if v["failed"] == "0"]
                    over = [v for v in group if v["failed"] == "1" and v not in misses]
                    assert len(missed) == int(entry["missed_by_product"]) and len(over) == int(
                        entry["product_only"]
                    )
                    rejected.append(
                        dict(
                            run=name,
                            freq=freq,
                            pol=channel,
                            batch=idx,
                            trial_width=len(group),
                            rejected=len(selected),
                            checked_angles=z["failed_angles"],
                            over_dense=len(misses),
                            over_angles=display(t["angle"] for t in misses),
                            missed_by_product=len(missed),
                            missed_angles=display(t["angle"] for t in missed),
                            product_only=len(over),
                            product_only_angles=display(t["angle"] for t in over),
                            dense_P=entry["trial_P"],
                            dense_E=entry["trial_E"],
                            P_misses=entry["trial_P_miss"],
                            E_misses=entry["trial_E_miss"],
                            peak_L2=max(float(t["relative_L2"]) for t in group),
                            released_x=orig[pair]["solution"],
                            discarded_x=entry["attempt_x"],
                        )
                    )
    write("attempts/peaks", queue)
    write("attempts/worst_coefficients", points)
    write("attempts/decisions", rejected)
    return points, queue, rejected


def report():
    points, queue, rejected = reductions()
    doc = [
        "# Airfoil reconstruction diagnostics",
        "",
        "[Report](../README.md) · [Delivered solutions](airfoil.md) · [All native checks](../results/attempts/checks.csv.gz) · [Discarded columns](../results/attempts/discarded.csv.gz) · [Decision differences](../results/attempts/decisions.csv)",
        "",
        "Instrumented four-thread replays use fresh validation samples. Their final solution, retained residual and field digests must match the original captures. All real checks, retries and suspensions are left in place. A checked column can pass individually and still be discarded with the rest of a rejected batch. No discarded field is delivered.",
        "",
        "## Checked and discarded batches",
        "",
        "P and E use a second independent dense audit of the entire trial. Dense only counts columns over P or E that passed the native check. Native only counts the reverse. The trial gate uses its own physical, scaled and sampled measurements. A mismatch need not change the complete-batch decision.",
        "",
        "| Run | Pol | Width | Native misses | P | E | Dense only | Native only | Trial P max | Trial E max | Trial L₂ max |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rejected:
        doc.append(
            f"| {r['run']} | {r['pol']} | {r['trial_width']} | {r['rejected']} | {r['P_misses']} | {r['E_misses']} | {r['missed_by_product']} | {r['product_only']} | {fmt(r['dense_P'])} | {fmt(r['dense_E'])} | {fmt(r['peak_L2'])} |"
        )
    doc.extend(
        [
            "",
            "## HH checks before any recovery",
            "",
            "Columns after the peak angle show the largest physical bound, dimensionless check, sampled check, inactive-row representation term, transported basis term and closure anywhere in the batch. The maxima can occur at different angles. The physical bound is the live product quantity. The table above contains independent P and E for the discarded blocks. A suspended direct batch has no trial row. [Peaks including VV and simultaneous terms](../results/attempts/peaks.csv)",
            "",
            "| Run | Start | Retained + new | Failed | Check | At | Physical | Scaled | Sample | Inactive | Transport | Closure |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for z in queue:
        if z["pol"] != "HH":
            continue
        vals = " | ".join(
            fmt(z[k])
            for k in (
                "max_physical",
                "max_dim",
                "max_sample",
                "max_inactive",
                "max_transport",
                "max_closure",
            )
        )
        doc.append(
            f"| {z['run']} | {z['start']} | {z['previous']} + {z['rank']} | {z['failed']} | {fmt(z['peak_checked'])} | {z['angle']}° | {vals} |"
        )
    doc.extend(
        [
            "",
            "## At the largest delivered HH coefficient error",
            "",
            "The relative L₂ error uses the independent dense coefficient vector at that angle. For an accepted trial, its representation, transport and closure use retained-system scaling. A direct result produced after rejection or suspension has no such trial decomposition. [Both polarizations](../results/attempts/worst_coefficients.csv)",
            "",
            "| Run | Angle | Delivered | Relative L₂ | Representation | Inactive | Transport | Closure | Largest weight |",
            "|---|---:|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for z in points:
        if z["pol"] == "HH":
            vals = " | ".join(
                fmt(z.get(k))
                for k in (
                    "relative_L2",
                    "representation",
                    "representation_inactive",
                    "transport",
                    "closure",
                    "largest_weight",
                )
            )
            doc.append(f"| {z['run']} | {z['angle']}° | {z['delivered']} | {vals} |")
    save("attempts", doc)
    print(len(points), "channel maxima", len(queue), "batches", len(rejected), "rejected")


if __name__ == "__main__":
    report()
