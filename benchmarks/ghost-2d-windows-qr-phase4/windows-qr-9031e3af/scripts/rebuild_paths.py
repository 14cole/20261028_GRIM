"""Leave a per-batch version trail for the two recorded 63-bit validation draws."""

import argparse
import json
from collections import defaultdict

from rollup import save, signed
from tables import OUT, read_table, write
from verify import GATES, unique

SOURCE = OUT / "replay"


def released_columns(create, runs, batches, outcomes, paths):
    """Resolve the numerical results to the assembly in force at batch release."""
    events = {}
    for a in read_table("assemblies", SOURCE):
        for target in json.loads(a["targets"]):
            key = a["run"], ("VV", "HH")[target], float(a["tolerance"])
            assert key not in events
            events[key] = a
    blocks = defaultdict(list)
    for lu in sorted({r["lu"] for r in outcomes.values()}):
        for r in read_table("columns/" + lu, SOURCE):
            assert outcomes[r["run"], r["pol"]]["lu"] == lu
            blocks[r["run"], r["pol"], r["batch"]].append(r)
    changes = {(v["run"], v["pol"]): v["start"] for v in paths if v["changed"]}
    used = set()
    details = []
    for v in paths:
        k, p, start = v["run"], v["pol"], v["start"]
        b = batches[k, p, str(start)]
        subset = sorted(blocks.pop((k, p, b["index"])), key=lambda r: int(r["position"]))
        assert [int(r["position"]) for r in subset] == list(range(start, start + v["width"]))
        key = k, p, float(v["after"])
        a = events[key]
        used.add(key)
        if v["matches_same_version_direct"] is not None:
            control = k.rsplit("-", 1)[0] + "-off"
            paired = events[control, p, key[2]]
            assert runs[control]["snapshot"] == runs[k]["snapshot"]
            assert runs[control]["mode"] == runs[k]["mode"]
            assert batches[control, p, str(start)]["mesh"] == b["mesh"]
            assert all(
                a[m] == paired[m] for m in ("seed", "event", "targets", "coefficients", "queries")
            )
        if (k, p) in changes:
            index = changes[k, p]
            part = "changed" if start == index else "prior" if start < index else "later"
        else:
            part = "unchanged"
        assert int(a["event"]) == int(part in {"changed", "later"})
        row = dict(
            run=k,
            pol=p,
            start=start,
            width=len(subset),
            batch=b["index"],
            phase=part,
            version=a["event"],
            tolerance=a["tolerance"],
            validation_draw=a["seed"],
            accepted=b["accepted_batches"],
            retry=v["fallback_columns"],
            first_angle=subset[0]["angle"],
            last_angle=subset[-1]["angle"],
        )
        for term in (
            "physical",
            "equilibrated",
            "field",
            "retained_p",
            "retained_e",
            "operator_p",
            "operator_e",
        ):
            worst = max(subset, key=lambda r: float(r[term]))
            limit = GATES.get(term, GATES["physical"] if term.endswith("_p") else GATES["equilibrated"])
            row[term] = worst[term]
            row[term + "_angle"] = worst["angle"]
            row[term + "_miss"] = sum(float(r[term]) > limit for r in subset)
        failed = [r for r in subset if float(r["equilibrated"]) > GATES["equilibrated"]]
        row["e_failed_retained_over"] = sum(
            float(r["retained_e"]) > GATES["equilibrated"] for r in failed
        )
        row["e_failed_operator_over"] = sum(
            float(r["operator_e"]) > GATES["equilibrated"] for r in failed
        )
        row["e_failed_both_terms_within"] = sum(
            max(float(r[t]) for t in ("retained_e", "operator_e")) <= GATES["equilibrated"]
            for r in failed
        )
        row["any_miss"] = sum(
            any(float(r[t]) > GATES[t] for t in ("physical", "equilibrated", "field")) for r in subset
        )
        details.append(row)
    # When the first batch changes factor, no column ever leaves on its input operator.
    unseen = {
        (v["run"], v["pol"], float(v["before"])) for v in paths if v["changed"] and not v["start"]
    }
    assert not blocks and (set(events) - used) == unseen
    for (name, pol), summary in outcomes.items():
        group = [v for v in details if v["run"] == name and v["pol"] == pol]
        for field in ("physical_miss", "equilibrated_miss", "field_miss", "any_miss"):
            assert sum(x[field] for x in group) == int(summary[field])
    if create:
        write("released", details, SOURCE)
    assert list(read_table("released", SOURCE)) == [{k: str(v) for k, v in x.items()} for x in details]
    return details


def changes_table(details):
    lines = [
        "",
        "## Errors by operator at release",
        "",
        "These are the HH results for the delayed-change tests with ordinary QR at the weighted fit and the inclusion draw. Only independent all-row E violations are counted. Prior counts directions released before a change. During refers to the complete batch containing that change. Later covers subsequent batches on the new operator. An earlier release is never retroactively attributed to a replacement factor. Unchanged covers channels without any version change. The last three columns count E failures with a retained term above 1e−12, an operator term above 1e−12 or both terms within the limit. A column exceeding the limit in both terms would count in each of the first two categories.",
        "",
        "[All released batches for both channels and all methods](../results/replay/released.csv) · [All versions](../results/replay/version_path.csv)",
        "",
        "| Case | Prior misses / columns | During | Later | Unchanged | Retained over | Operator over | Both terms within |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    selected = [
        r
        for r in details
        if r["pol"] == "HH" and r["run"].startswith("L") and r["run"].endswith("-w-auto")
    ]

    def display(title, g):
        cells = [title]
        for part in ("prior", "changed", "later", "unchanged"):
            sub = [r for r in g if r["phase"] == part]
            cells.append(f"{sum(r['equilibrated_miss'] for r in sub)} / {sum(r['width'] for r in sub)}")
        for field in ("e_failed_retained_over", "e_failed_operator_over", "e_failed_both_terms_within"):
            cells.append(str(sum(r[field] for r in g)))
        lines.append("| " + " | ".join(cells) + " |")

    for run in sorted({v["run"] for v in selected}):
        display(run, [v for v in selected if v["run"] == run])
    display("**All**", selected)
    return lines


def build(create=False, partial=False):
    runs = {x["run"]: x for x in read_table("runs", SOURCE)}
    outcomes = unique("accuracy", "run pol", SOURCE)
    batches = unique("batches", "run pol start", SOURCE)
    calls = defaultdict(list)
    found = {}
    for t in read_table("traces", SOURCE):
        if t["would_rebuild"] == "True":
            p = ("VV", "HH")[int(t["target"])]
            k = t["run"], p, t["start"]
            assert k not in found
            found[k] = t
    for c in read_table("calls", SOURCE):
        calls[c["run"], c["index"]].append(c)
    rows = []
    for key, b in batches.items():
        name, p, start = key
        spec = runs[name]
        if spec["profile"] != "capture":
            continue
        call = calls[name, b["index"]]
        t = found.pop(key, {})
        changed = b["before"] != b["after"]
        assert bool(t) == changed
        if changed:
            assert any(v["before"] != v["after"] for v in call)
            assert float(b["after"]) < float(b["before"])
            assert float(t["maximum"]) > float(t["limit"])
        prior = int(t["retained"] or 0) if changed else 0
        retry = int(b["fallback_columns"])
        if prior:
            assert retry == int(b["count"])
        direct = [v for v in call if v["full_width"] == "True" and v["after_check"] == "True"]
        if retry:
            assert retry == int(b["count"]) and direct
        same = None
        control = name.rsplit("-", 1)[0] + "-off"
        if spec["mode"] == "weighted" and spec["rhs"] != "off":
            reference = batches[control, p, start]
            assert reference["rhs"] == b["rhs"]
            if b["after"] == reference["after"]:
                same = b["solution"] == reference["solution"]
        rows.append(
            dict(
                run=name,
                pol=p,
                start=int(start),
                width=int(b["count"]),
                before=b["before"],
                after=b["after"],
                changed=changed,
                trigger_width=t.get("width"),
                trigger_local=t.get("local"),
                trigger_row=t.get("responsible"),
                trigger_max=t.get("maximum"),
                prior_basis=t.get("retained"),
                prior_version=t.get("version"),
                fallback_columns=retry,
                retained_after=int(b["retained"]),
                native_failures=int(b["failed_count"]),
                direct_after_check=len(direct),
                matches_same_version_direct=same,
                solution=b["solution"],
            )
        )
    assert not found
    details = released_columns(create, runs, batches, outcomes, rows)
    name = "version_path"
    if create:
        write(name, rows, SOURCE)
    stored = list(read_table(name, SOURCE))
    assert stored == [{k: str(v) if v is not None else "" for k, v in row.items()} for row in rows]
    print(
        len(rows),
        "numerical batches,",
        sum(t["changed"] for t in rows),
        "version changes,",
        sum(bool(t["changed"] and int(t["prior_basis"] or 0)) for t in rows),
        "with a prior basis.",
    )
    if not create:
        return
    lines = [
        "# Operator changes with recorded validation draws",
        "",
        "[Analysis](../REBUILD.md) · [All numerical results](../results/replay/accuracy.csv) · [Every batch](../results/replay/version_path.csv) · [All sample checks](../results/replay/traces.csv)",
        "",
        "Each line covers one VV and HH sweep. A run name starting with R specifies whether the initial draw included row 2842 and the requested thread count. L tests a delayed change on that same inclusion draw. The integer following grid, reverse or rotate gives the thread count. The integer after w is the requested batch width. Zero-based positions refer to request order. A local index in a basis solve is a basis vector. It has no incident angle. Cleared and failed controller checks are distinct from the independent dense results.",
        "",
        "Retry is the number of angular columns retried in full batches, excluding the operator's own recursive inverse solve. Direct agreement is reported only for the batch containing the change, when the direct control ended at the same tolerance. An accepted compressed solution is normally different from direct even when both pass. Counts are P / E / F misses out of 361 in the indicated polarization.",
        "",
        "| Run | Trigger pol and start | Trigger width and local index | Previous basis | Rejected row | Max sample error | Retry | Direct agreement | VV misses | HH misses |",
        "|---|---|---|---:|---:|---:|---:|---|---:|---:|",
    ]

    def count(k, p):
        a = outcomes[k, p]
        return " / ".join(a[t + "_miss"] for t in ("physical", "equilibrated", "field"))

    for k, r in runs.items():
        if r["profile"] != "capture":
            continue
        trigger = [x for x in rows if x["run"] == k and x["changed"]]
        assert len(trigger) <= 1
        if trigger:
            x = trigger[0]
            cells = [
                f"{x['pol']} {x['start']}",
                f"{x['trigger_width']} / {x['trigger_local']}",
                x["prior_basis"] or "—",
                x["trigger_row"],
                format(float(x["trigger_max"]), ".6g"),
            ]
            same = {None: "—", True: "Identical", False: "Different"}[x["matches_same_version_direct"]]
        else:
            cells = ["—"] * 5
            same = "—"
        lines.append(
            "| "
            + " | ".join([k, *cells, r["fallback_columns"], same, count(k, "VV"), count(k, "HH")])
            + " |"
        )
    lines.extend(changes_table(details))
    if not partial:
        lines.extend(
            [
                "",
                "## Conditional timing",
                "",
                "Every comparison has four independent alternating pairs. Ordinary, support and direct compare omission → inclusion with the angular setting fixed. HitQR and missQR compare ordinary → support for the inclusion and omission draws respectively. All fits are weighted. Cost is conditional on the two observed samples. These trials are separate from the fresh unconditioned benchmark. Times are seconds and memory is MiB. The angular stage includes any rebuild requested during solution.",
                "",
                "[Full run metrics](../results/replay/runs.csv) · [Pairs](../results/replay/pairs.csv) · [Detailed estimates](../results/replay/contrasts.csv)",
                "",
                "| Threads | Contrast | Solver | Change | Range | Process | CPU | Angular | Working set | Commit | Matching fields |",
                "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for rec in read_table("contrasts", SOURCE):

            def med(k):
                return " → ".join(format(float(rec[k + "_" + side]), ".2f") for side in "AB")

            lines.append(
                "| "
                + " | ".join(
                    [
                        rec["threads"],
                        rec["contrast"],
                        med("solver_s"),
                        signed(rec["solver_s_pct"]),
                        signed(rec["solver_s_min"]) + " to " + signed(rec["solver_s_max"]),
                        med("wall_s"),
                        med("cpu_s"),
                        med("angular_s"),
                        med("peak_MiB"),
                        med("peak_commit_MiB"),
                        rec["field_matches"] + "/8",
                    ]
                )
                + " |"
            )
    save("version-paths", lines)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    cli = argparse.ArgumentParser()
    cli.add_argument("--partial", action="store_true")
    build(True, cli.parse_args().partial)
