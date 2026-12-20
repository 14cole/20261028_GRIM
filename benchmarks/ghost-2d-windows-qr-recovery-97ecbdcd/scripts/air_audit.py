"""Reconcile the full airfoil controls with Phase 4 and measure delivered coefficient changes."""

from collections import defaultdict
from itertools import combinations

import numpy as np

from config import RAW, PHASE4, POL, read
from columns import fields
from tables import read_table, write
from metrics import fetch
from audit import ranges

OLD = PHASE4 / "windows-qr-9031e3af" / "results"


def diff(names, pol, jobs, errors):
    result = []
    ip = POL.index(pol)
    for a, b in combinations(names, 2):
        control = [v for v in jobs[a]["batches"] if v["pol"] == pol]
        other = [v for v in jobs[b]["batches"] if v["pol"] == pol]
        old = errors[a, pol]
        new = errors[b, pol]
        assert (
            old["mesh"] == new["mesh"]
            and old["lu"] == new["lu"]
            and old["peak"] == new["peak"]
        )
        field = abs(fields(a)[:, ip] - fields(b)[:, ip]) / float(old["peak"])
        rho = []
        for c, y in zip(control, other, strict=True):
            assert c["rhs"] == y["rhs"] and c["mesh"] == y["mesh"]
            assert c["start"] == y["start"] == len(rho)
            if c["solution"] == y["solution"]:
                rho.extend([0.0] * c["count"])
                continue
            ca = fetch(RAW / a, c, "x")
            cy = fetch(RAW / b, y, "x")
            for i in range(0, c["count"], 16):
                sl = slice(i, i + 16)
                v = np.linalg.norm(cy[:, sl] - ca[:, sl], axis=0) / np.linalg.norm(
                    ca[:, sl], axis=0
                )
                rho.extend(v.tolist())
            del ca, cy
        assert len(rho) == len(field) == 361
        result.append(
            dict(
                control=a,
                candidate=b,
                threads=old["threads"],
                fit=old["mode"],
                freq=old["freq"],
                pol=pol,
                relative_x=max(rho),
                at_x=int(np.argmax(rho)),
                field_delta=max(field),
                at_field=int(np.argmax(field)),
                same_solution=max(rho) == 0,
                same_field=max(field) == 0,
                control_field=old["field"],
                candidate_field=new["field"],
                control_equilibrated=old["equilibrated"],
                candidate_equilibrated=new["equilibrated"],
            )
        )
    return result


def main():
    old = {r["run"]: r for r in read_table("runs", OLD) if r["run"].startswith("air")}
    integrity = {
        (r["freq"], r["variant"], int(r["index"])): r
        for r in read_table("airfoil/budget_integrity", OLD)
    }
    hist = {
        (r["key"], r["fit"], r["pol"]): r for r in read_table("airfoil/channels", OLD)
    }
    errors = {
        (x["run"], x["pol"]): x
        for x in read_table("accuracy")
        if x["run"].startswith("app")
    }
    runs = {
        x["run"]: x
        for x in read_table("runs")
        if x["run"].startswith("app")
        and x["profile"] == "capture"
        and (x["run"], "VV") in errors
    }
    factors = {
        (x["run"], x["pol"]): x for x in read_table("factors") if x["run"] in runs
    }
    jobs = {k: read(RAW / k / "worker.json") for k in runs}
    channels = []
    evidence = []
    delta = []
    failures = []
    bucket = defaultdict(list)
    for name, item in runs.items():
        arm = item["arm"]
        t = item["threads"]
        f = str(int(float(item["freq"])))
        fit = item["mode"][0]
        bucket[f, t, fit].append(name)
        job = jobs[name]
        for pol in POL:
            row = errors[name, pol]
            fac = factors[name, pol]
            spans = [b for b in job["batches"] if b["pol"] == pol]
            assert [b["count"] for b in spans] == [256, 105]
            assert int(row["columns"]) == 361 and row["ref_threads"] == "4"
            ids = [s["index"] for s in spans]
            bad = []
            for check in job["checks"]:
                if check["index"] not in ids or check["kind"] != "proposal":
                    continue
                batch = job["batches"][check["index"]]
                for j in check["failures"]:
                    theta = batch["start"] + j
                    bad.append(theta)
                    failures.append(
                        dict(
                            run=name,
                            pol=pol,
                            angle=theta,
                            batch=check["index"],
                            checked=check["checked"][j],
                            sampled=check["sampled"][j]
                            if check.get("sampled") is not None
                            and len(check["sampled"]) > j
                            else None,
                            fallback=batch["fallback_columns"],
                        )
                    )
            rejected = [b for b in spans if b["fallback_batches"]]
            ranked = [r["rank"] for r in job["proposals"] if r["index"] in ids]
            native = {
                k: fac.get(k)
                for k in (
                    "accepted_batches",
                    "solved_columns",
                    "fallback_columns",
                    "suspended_batches",
                    "basis_restarts",
                    "retained_corrected_columns",
                    "sheet_corrected_columns",
                    "retained_before",
                    "retained_checked_error",
                    "max_reconstructed_backward_error",
                    "support_rows_skipped",
                    "max_rank",
                    "inverse_rank",
                    "geometry_coefficients",
                    "retained_bytes",
                    "inverse_bytes",
                )
            }
            summary = dict(
                run=name,
                pol=pol,
                threads=t,
                arm=arm,
                fit=fit,
                freq=f,
                dofs=item["dofs"],
                snapshot=item["snapshot"],
                backend=item["backend"],
                proposal_ranks=ranked,
                failed_count=len(bad),
                failed_angles=ranges(bad),
                max_failed=max(
                    (
                        v["checked"]
                        for v in failures
                        if v["run"] == name and v["pol"] == pol
                    ),
                    default=None,
                ),
                pre_rejection_s=sum(x["pre_rejection_s"] or 0 for x in rejected),
                retry_s=sum(x["retry_s"] for x in spans),
                **native,
            )
            for k in (
                "physical",
                "equilibrated",
                "field",
                "physical_miss",
                "equilibrated_miss",
                "field_miss",
                "any_miss",
                "relative_L2",
                "accepted",
            ):
                summary[k] = row[k]
            channels.append(summary)
            if arm == "R":
                continue
            suffix = "auto" if arm == "B" else "qr"
            variant = fit + "-" + suffix
            key = f"air{f}t{t}"
            p = hist[key, fit, pol]
            earlier = key + "-" + variant
            v = old[earlier]
            assert (
                v["snapshot"] == item["snapshot"]
                and v["dofs"] == item["dofs"]
                and v["backend"] == item["backend"]
            )
            blocks = []
            for b in spans:
                q = integrity[f, variant, b["index"]]
                assert q["mesh"] == b["mesh"] and q["pol"] == pol
                assert q["rhs_" + t] == b["rhs"]
                blocks.append(q["solution_" + t] == b["solution"])
            evidence.append(
                dict(
                    run=name,
                    prior=earlier,
                    pol=pol,
                    same_rhs=True,
                    same_mesh=True,
                    same_snapshot=True,
                    same_solution=all(blocks),
                    same_full_field=v["field"] == item["field_hash"],
                    solved_old=p["solved_columns_" + suffix],
                    solved_now=fac["solved_columns"],
                    failures_old=p["failed_count_" + suffix],
                    failures_now=len(bad),
                    retry_old=p["fallback_columns_" + suffix],
                    retry_now=fac["fallback_columns"],
                    prior_any=p["any_" + suffix],
                    current_any=row["any_miss"],
                    field_old=p["field_" + suffix],
                    field_now=row["field"],
                    field_digest=v["field"],
                    current_digest=item["field_hash"],
                )
            )
    for code, names in bucket.items():
        assert len(names) == 3, code
        for p in POL:
            delta.extend(diff(sorted(names), p, jobs, errors))
    write("airfoil/channels", channels)
    write("airfoil/history", evidence)
    write("airfoil/differences", delta)
    write(
        "airfoil/rejected",
        failures,
        columns="run pol angle batch checked sampled fallback".split(),
    )
    print(
        len(channels),
        "delivered channels,",
        len(failures),
        "failed proposal columns,",
        len(evidence),
        "Phase 4 checks,",
        len(delta),
        "pairwise changes",
    )


if __name__ == "__main__":
    main()
