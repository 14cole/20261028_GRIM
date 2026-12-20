"""Check refit timing against saved HH vectors and two independent direct anchors."""

from collections import Counter
from functools import lru_cache

import numpy as np
from config import RAW, read
from metrics import fetch
from tables import read_table, write


def norm(x):
    return np.linalg.norm(x, axis=0)


@lru_cache(maxsize=4)
def direct_anchor(name):
    w = read(RAW / name / "worker.json")
    hh = [x for x in w["batches"] if x["pol"] == "HH"]
    assert w["job"]["rhs"] == "off" and len({tuple(r["after"]) for r in hh}) == 1
    assert not any(x["accepted_batches"] for x in hh)
    b, x = [
        np.column_stack([fetch(RAW / name, v, part) for v in hh]) for part in ("b", "x")
    ]
    assert b.shape == x.shape == (4500, 361)
    return dict(b=b, x=x, tol=hh[-1]["after"][0], mesh=hh[-1]["mesh"])


def main():
    summary = []
    batches = []
    section = {
        (x["run"], int(x["batch"])): x
        for x in read_table("sections")
        if x["pol"] == "HH"
    }
    for a in sorted(
        read_table("accuracy"), key=lambda v: (v["threads"], v["arm"], v["run"])
    ):
        key = a["key"]
        if not (
            a["pol"] == "HH"
            and a["mode"] == "weighted"
            and (
                key.startswith(("include", "omit", "late36", "version", "s5v"))
                or key in ("prev5", "full005")
            )
        ):
            continue
        name = a["run"]
        meta = read(RAW / name / "worker.json")
        t, arm = a["threads"], a["arm"]
        prefix = t + "-" + arm + "wD"
        anchors = [direct_anchor(flag + prefix) for flag in ("omit", "include")]
        assert all(z["mesh"] == a["mesh"] for z in anchors)
        before = [x for x in meta["batches"] if x["pol"] == "VV"]
        hh = [x for x in meta["batches"] if x["pol"] == "HH"]
        assert all(x["mesh"] == a["mesh"] for x in hh)
        try_rows = before[0]["hm_rows"]
        assert before[0]["before"] == before[0]["after"]
        lower = len(batches)
        prior = 0
        for i, entry in enumerate(hh):
            j = entry["index"]
            s = section[name, j]
            lo, hi = int(s["start_angle"]), int(s["end_angle"]) + 1
            assert int(s["count"]) == hi - lo
            after = entry["after"]
            changed = entry["before"] != after
            calls = [v for v in meta["calls"] if v["index"] == j]
            altered = [v for v in calls if v["before"] != v["after"]]
            assert changed == bool(altered)
            if i:
                assert hh[i - 1]["after"] == entry["before"]
            b, x = [fetch(RAW / name, entry, part) for part in ("b", "x")]
            # Look up by the original incident angle. No value is transferred
            # between solves. The vectors are read only after the public return.
            identical = all(np.array_equal(b, z["b"][:, lo:hi]) for z in anchors)
            diff_b = max(max(norm(b - z["b"][:, lo:hi]) / norm(b)) for z in anchors)
            den = norm(x)
            distances = [norm(x - z["x"][:, lo:hi]) / den for z in anchors]
            separation = (
                norm(anchors[0]["x"][:, lo:hi] - anchors[1]["x"][:, lo:hi]) / den
            )
            match = [v for v, z in enumerate(anchors) if z["tol"] == after[0]]
            same = match[0] if len(match) == 1 else None
            extra = {}
            if same is not None:
                extra = dict(
                    nearer_reported=int((distances[same] < distances[1 - same]).sum()),
                    max_to_reported=max(distances[same]),
                    min_to_other=min(distances[1 - same]),
                )
            batches.append(
                dict(
                    run=name,
                    threads=t,
                    arm=arm,
                    pol="HH",
                    batch=j,
                    first=lo,
                    last=hi - 1,
                    count=hi - lo,
                    before=entry["before"],
                    after=after,
                    changed=changed,
                    prior_basis=prior,
                    restart=entry["basis_restarts"],
                    reused=entry["reused_basis_batches"],
                    retained=entry["retained"],
                    accepted=entry["accepted_batches"],
                    suspended=entry["suspended_batches"],
                    small=entry["small_batches"],
                    failed_proposals=entry["failed_count"],
                    fallback=entry["fallback_columns"],
                    solve_widths=[v["count"] for v in calls],
                    change_widths=[v["count"] for v in altered],
                    change_after_check=[v["after_check"] for v in altered],
                    changed_call_s=sum(v["seconds"] for v in altered),
                    containing_after=2842 in entry["hm_rows"],
                    rows_after=entry["hm_rows"],
                    identical_rhs=identical,
                    max_rhs_relative=diff_b,
                    omit_anchor="omit" + prefix,
                    include_anchor="include" + prefix,
                    max_to_omit=max(distances[0]),
                    max_to_include=max(distances[1]),
                    anchor_gap_min=min(separation),
                    anchor_gap_max=max(separation),
                    **extra,
                    **{
                        z: s[z]
                        for z in (
                            "physical",
                            "physical_miss",
                            "equilibrated",
                            "equilibrated_miss",
                            "field",
                            "field_miss",
                        )
                    },
                )
            )
            prior = entry["retained"]
        cells = batches[lower:]
        started = hh[0]["before"]
        changes = [z for z in cells if z["changed"]]
        final = hh[-1]["after"]
        summary.append(
            dict(
                run=name,
                threads=t,
                arm=arm,
                width=a["width"],
                rhs=a["rhs"],
                first=a["first"],
                initial_joint_has_2842=2842 in try_rows,
                initial_joint_sample=try_rows,
                operator_start=started,
                operator_end=final,
                changed_batch_starts=[r["first"] for r in changes],
                change_count=len(changes),
                total_batches=len(cells),
                accepted_batches=sum(z["accepted"] for z in cells),
                suspended_batches=sum(z["suspended"] for z in cells),
                small_batches=sum(z["small"] for z in cells),
                fallback_columns=sum(z["fallback"] for z in cells),
                earlier_physical_misses=sum(
                    int(z["physical_miss"]) for z in cells if z["after"] != final
                ),
                earlier_equilibrated_misses=sum(
                    int(z["equilibrated_miss"]) for z in cells if z["after"] != final
                ),
                earlier_field_misses=sum(
                    int(z["field_miss"]) for z in cells if z["after"] != final
                ),
                distinct_returned=len({tuple(v["after"]) for v in cells}),
                before_last_version=sum(
                    v["count"] for v in cells if v["after"] != final
                ),
                accepted_with_reuse_on_change=sum(
                    v["count"]
                    for v in cells
                    if v["changed"] and v["reused"] and v["accepted"]
                ),
                discarded_on_change=sum(v["fallback"] for v in cells if v["changed"]),
                failed_proposals_on_change=sum(
                    v["failed_proposals"] for v in cells if v["changed"]
                ),
                changed_call_s=sum(v["changed_call_s"] for v in cells),
                identical_rhs=all(v["identical_rhs"] for v in cells),
                max_rhs_relative=max(v["max_rhs_relative"] for v in cells),
                columns=sum(v["count"] for v in cells),
                nearer_reported=sum(v.get("nearer_reported", 0) for v in cells),
                max_to_reported=max(
                    (v["max_to_reported"] for v in cells if "max_to_reported" in v),
                    default=None,
                ),
                min_to_other=min(
                    (v["min_to_other"] for v in cells if "min_to_other" in v),
                    default=None,
                ),
                physical_miss=a["physical_miss"],
                equilibrated_miss=a["equilibrated_miss"],
                field_miss=a["field_miss"],
            )
        )
    write("version_comparisons", summary)
    write("version_batches", batches, zipped=True)
    print(
        len(summary),
        "HH comparisons",
        len(batches),
        "batches",
        Counter(v["distinct_returned"] for v in summary),
    )
    print(
        "observed reused on change",
        [(v["run"], v["first"]) for v in batches if v["changed"] and v["reused"]],
    )
    print(
        "alternative nearest",
        [
            (v["run"], v["first"])
            for v in batches
            if v.get("nearer_reported") != v["count"]
        ][:12],
    )


if __name__ == "__main__":
    main()
