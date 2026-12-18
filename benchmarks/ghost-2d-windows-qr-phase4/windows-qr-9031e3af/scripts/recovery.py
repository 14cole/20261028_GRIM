"""Reconcile trial checks, full retries, rank decisions and returned-column audits."""

from collections import defaultdict

from rollup import fmt, save
from tables import OUT, read_table, write
from transitions import display
from verify import GATES


def classification(b, proposals):
    if int(b["fallback_batches"]):
        if int(b["native_checks"]):
            return "check rejection" if int(b["failed_count"]) else "operator mismatch"
        return "basis fallback"
    if int(b["accepted_batches"]):
        return "accepted"
    if int(b["suspended_batches"]):
        return "suspended"
    if int(b["small_batches"]):
        return "small"
    if proposals:
        return "uncompressed after QR"
    return "direct"


def paths():
    lookup = {r["run"]: r for r in read_table("runs")}
    checks = defaultdict(list)
    calls = defaultdict(list)
    props = defaultdict(list)
    events = defaultdict(list)
    for file in sorted((OUT / "native").glob("*.csv.gz")):
        for c in read_table("native/" + file.name.removesuffix(".csv.gz")):
            checks[c["run"], c["batch"]].append(c)
    for tab, store in (("calls", calls), ("proposals", props)):
        for z in read_table(tab):
            store[z["run"], z["index"]].append(z)
    for b in read_table("batches"):
        if lookup[b["run"]]["profile"] == "capture" and int(b["logical_count"]):
            events[b["run"], b["pol"]].append(b)
    actions = []
    for name, run in lookup.items():
        if run["profile"] != "lu":
            continue
        rows = defaultdict(list)
        for r in read_table("columns/" + name):
            rows[r["run"], r["pol"]].append(r)
        for spec, channel in rows.items():
            k, p = spec
            assert len(channel) == 361
            x = lookup[k]
            previous = 0
            routed = 0
            for batch in events[spec]:
                ident = k, batch["index"]
                trial = checks[ident]
                proposal = props[ident]
                length = int(batch["logical_count"])
                start = int(batch["start"])
                vectors = channel[start : start + length]
                assert start == routed and len(vectors) == length
                routed += length
                failed = [r for r in trial if int(r["failed"])]
                assert len(failed) == int(batch["failed_count"])
                assert len(trial) == int(batch["native_checks"]) * length
                action = classification(batch, proposal)
                if failed:
                    assert action == "check rejection"
                    if batch["factor"] == "HMatrixFactor":
                        assert int(batch["fallback_columns"]) == length and int(batch["retained"]) == 0
                        fix = [
                            c
                            for c in calls[ident]
                            if c["full_width"] == "True" and c["after_check"] == "True"
                        ]
                        assert len(fix) == 1 and float(fix[0]["seconds"]) == float(batch["retry_s"])
                if action == "accepted":
                    assert not failed
                worst = max(trial, key=lambda r: float(r["checked"])) if trial else {}
                line = dict(
                    run=k,
                    lu=name,
                    block=x["block"],
                    case=x["case"],
                    variant=x["variant"],
                    freq=x["freq"],
                    threads=x["threads"],
                    batch=batch["index"],
                    pol=p,
                    action=action,
                    start=start,
                    count=length,
                    active_rows=batch["active_rows"],
                    full_rows=batch["n"],
                    passed_rows=" ".join(r["rows"] for r in proposal),
                    skipped_rows=batch["support_rows_skipped"],
                    proposal_count=len(proposal),
                    prior_rank=previous,
                    rank=" ".join(r["rank"] if r["rank"] != "" else "none" for r in proposal),
                    retained_rank=batch["retained"],
                    solved_columns=batch["solved_columns"],
                    checked=len(trial),
                    rejected=len(failed),
                    checked_max=worst.get("checked"),
                    checked_angle=worst.get("angle"),
                    sampled_max=max(
                        (float(r["sampled"]) for r in trial if r["sampled"] != ""), default=None
                    ),
                    failed_angles=display(r["angle"] for r in failed),
                    operator_before=batch["before"],
                    operator_after=batch["after"],
                    fallback_columns=batch["fallback_columns"],
                    calls=" ".join(c["count"] for c in calls[ident]),
                    basis_s=sum(
                        float(c["seconds"]) for c in calls[ident] if c["full_width"] == "False"
                    ),
                    check_s=batch["check_s"],
                    proposal_s=sum(float(t["qr_stage_s"]) for t in proposal),
                    through_check_s=batch["pre_rejection_s"],
                    angular_s=batch["angular_s"],
                    retry_s=batch["retry_s"],
                    before_rejection_s=batch["pre_rejection_s"] if failed else None,
                )
                previous = int(batch["retained"])
                union = set()
                for g, v in GATES.items():
                    z = {i for i, c in enumerate(vectors) if float(c[g]) > v}
                    line[g + "_miss"] = len(z)
                    line[g + "_peak"] = max(float(c[g]) for c in vectors)
                    line[g + "_angles"] = display(vectors[i]["angle"] for i in sorted(z))
                    union.update(z)
                line["any_miss"] = len(union)
                actions.append(line)
            assert routed == 361
    write("routing", actions, zipped=True)
    recovery = [
        a for a in actions if a["action"] in ("check rejection", "basis fallback", "operator mismatch")
    ]
    write("recovery", recovery)
    overview = [
        "# Angular recovery and retries",
        "",
        "[Report](../README.md) · [All routes](../results/routing.csv.gz) · [Recovery records](../results/recovery.csv)",
        "",
        "These times come from instrumented runs. The timer through the check includes QR, basis solves and checks. Retry is the subsequent full solve. Angular is the inclusive time. The final misses refer to the returned columns after recovery. Separate clean paired totals include the cost of all real recoveries.",
        "",
        "| Run | Pol | Start / width | Reason | New rank | Failed | Peak checked | Peak sampled | Through check s | Retry s | Angular s | Returned misses |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for a in recovery:
        overview.append(
            f"| {a['run']} | {a['pol']} | {a['start']} / {a['count']} | {a['action']} | {a['rank']} | {a['rejected']} | {fmt(a['checked_max'])} | {fmt(a['sampled_max'])} | {fmt(a['through_check_s'])} | {fmt(a['retry_s'])} | {fmt(a['angular_s'])} | {a['any_miss']} |"
        )
    if not recovery:
        overview.append("\nNo recovery recorded in this export.")
    save("recovery", overview)
    print(
        len(actions),
        "logical batches,",
        len(recovery),
        "fallbacks,",
        sum(a["rejected"] for a in actions),
        "checked columns rejected",
    )


if __name__ == "__main__":
    paths()
