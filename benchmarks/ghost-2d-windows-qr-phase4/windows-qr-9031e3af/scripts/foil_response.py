"""Compare two delivered angular paths, holding the applied H-matrix fit fixed.

Only differences between completed results are computed here. The comparisons
neither combine coefficients for a solve nor apply one operator to another run.
"""

import argparse

import numpy as np

from columns import audit
from config import RAW, read
from metrics import fetch
from reference_links import reference_for
from rollup import fmt, save
from tables import OUT, write


def measure(base):
    readout, _, raw, refs = audit(reference_for(base))
    results = {(r["run"], r["pol"]): r for r in readout}
    dense = {(r["pol"], r["position"]): r for r in refs}
    values = {(r["run"], r["pol"], r["position"]): r for r in raw}
    changes = []
    summaries = []

    def amplitude(r):
        return complex(r["real"], r["imag"])

    for fit in ("s", "w"):
        x, y = [base + "-" + fit + "-" + method for method in ("auto", "qr")]
        left, right = [read(RAW / t / "worker.json") for t in (x, y)]
        assert left["snapshot"] == right["snapshot"]
        assert left["job"]["mode"] == right["job"]["mode"]
        for b, c in zip(left["batches"], right["batches"], strict=True):
            assert all(b[k] == c[k] for k in ("n", "start", "pol", "mesh", "rhs", "count"))
            pol = b["pol"]
            peak = results[x, pol]["peak"]
            assert peak == results[y, pol]["peak"]
            a = fetch(RAW / x, b, "x")
            u = fetch(RAW / y, c, "x")
            for h in range(0, b["count"], 16):
                window = slice(h, h + 16)
                auto_norm = np.linalg.norm(a[:, window], axis=0)
                assert (auto_norm > 0).all()
                delta = np.linalg.norm(u[:, window] - a[:, window], axis=0) / auto_norm
                assert np.isfinite(delta).all()
                for j, v in enumerate(delta):
                    i = b["start"] + h + j
                    first = values[x, pol, i]
                    last = values[y, pol, i]
                    ref = dense[pol, i]
                    assert first["angle"] == last["angle"] == ref["angle"] == i
                    diff = (amplitude(last) - amplitude(first)) / peak
                    record = dict(
                        key=base,
                        fit=fit,
                        pol=pol,
                        control=x,
                        candidate=y,
                        index=b["index"],
                        angle=i,
                        x_relative_to_auto=v,
                        complex_change=abs(diff),
                        change_re=diff.real,
                        change_im=diff.imag,
                        ordinary_retry=b["fallback_columns"],
                        ordinary_suspended=b["suspended_batches"],
                        candidate_retry=c["fallback_columns"],
                        candidate_suspended=c["suspended_batches"],
                    )
                    for metric in (
                        "relative_L2",
                        "field",
                        "physical",
                        "equilibrated",
                        "retained_e",
                        "operator_e",
                    ):
                        record[metric + "_auto"] = first[metric]
                        record[metric + "_qr"] = last[metric]
                    changes.append(record)
            del a, u
        for p in ("VV", "HH"):
            group = [v for v in changes if v["fit"] == fit and v["pol"] == p]
            assert [v["angle"] for v in group] == list(range(361))
            summary = dict(
                key=base,
                fit=fit,
                pol=p,
                control=x,
                candidate=y,
                dofs=left["dofs"],
                freq=left["job"]["freq"],
                threads=left["job"]["threads"],
            )
            for name, w in (("auto", left), ("qr", right)):
                blocks = [v for v in w["batches"] if v["pol"] == p]
                for k in (
                    "failed_count",
                    "solved_columns",
                    "fallback_columns",
                    "suspended_batches",
                    "accepted_batches",
                    "retry_s",
                    "pre_rejection_s",
                ):
                    part = (
                        blocks if k != "pre_rejection_s" else [v for v in blocks if v["failed_count"]]
                    )
                    summary[k + "_" + name] = sum(v[k] for v in part)
                summary["any_" + name] = results[w["job"]["label"], p]["any_miss"]
            for k in (
                "x_relative_to_auto",
                "complex_change",
                "relative_L2_auto",
                "relative_L2_qr",
                "field_auto",
                "field_qr",
                "physical_auto",
                "physical_qr",
                "equilibrated_auto",
                "equilibrated_qr",
            ):
                peak_row = max(group, key=lambda v: v[k])
                summary[k] = peak_row[k]
                summary[k + "_angle"] = peak_row["angle"]
            for metric in ("relative_L2", "field"):
                summary[metric + "_increase"] = sum(
                    r[metric + "_qr"] > r[metric + "_auto"] for r in group
                )
            summaries.append(summary)
    return summaries, changes


def main(partial):
    rows = []
    angles = []
    for base in [f"air{i}t{n}" for n in (4, 1) for i in range(1, 11)]:
        if partial and not (RAW / (reference_for(base)) / "done.json").is_file():
            continue
        s, c = measure(base)
        rows.extend(s)
        angles.extend(c)
        print(
            base, "verified", len(c), "matched columns", sum(r["any_qr"] for r in s), "candidate misses"
        )
    dest = RAW / "drift-preview" if partial else OUT
    write("airfoil/solution_change", angles, dest, True)
    write("airfoil/channels", rows, dest)
    if partial:
        return
    doc = [
        "# Airfoil angular behavior by frequency",
        "",
        "[Report](../README.md) · [Channel data](../results/airfoil/channels.csv) · [All changes](../results/airfoil/solution_change.csv.gz) · [Recovery stages](recovery.md) · [Continuous timing](series.md)",
        "",
        "Each pair holds the fit fixed, comparing ordinary auto → support QR. Every row covers 361 returned solutions at 1° spacing in the original order. Failed counts refer to checked proposals. Solved RHS includes all angular solves and complete retries. The final column counts delivered columns failing any original limit. Timings are separate.",
        "",
        "The two L₂ peaks compare each solution against dense LU. ΔX is the largest direct difference between the two delivered solutions divided by the ordinary solution norm per angle. ΔF is the largest delivered complex difference divided by the peak magnitude of the corresponding dense field. A large coefficient change does not imply the same field change. Peaks can occur at different directions.",
    ]
    for budget in (4, 1):
        for p in ("VV", "HH"):
            doc.extend(
                [
                    "",
                    f"## {p} · {budget} thread" + ("s" if budget > 1 else ""),
                    "",
                    "| GHz | Fit | Failed | Solved RHS | L₂ peaks | ΔX | At | F peaks | ΔF | Delivered misses |",
                    "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for r in rows:
                if r["pol"] != p or r["threads"] != budget:
                    continue

                def pair(k, integer=False):
                    return " → ".join(
                        str(r[k + "_" + side]) if integer else fmt(r[k + "_" + side])
                        for side in ("auto", "qr")
                    )

                mode = "Weighted" if r["fit"] == "w" else "Standard"
                doc.append(
                    f"| {r['freq']:g} | {mode} | {pair('failed_count', True)} | {pair('solved_columns', True)} | {pair('relative_L2')} | {fmt(r['x_relative_to_auto'])} | {r['x_relative_to_auto_angle']}° | {pair('field')} | {fmt(r['complex_change'])} | {pair('any', True)} |"
                )
    save("airfoil", doc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--partial", action="store_true")
    main(parser.parse_args().partial)
