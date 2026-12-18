"""Align the original independent high-band Windows diagnostics with the new controls."""

import csv
from collections import defaultdict

from config import LIMIT, PREV, PRIOR, RAW, norm_sha, read
from tables import write
from transitions import display


def history():
    manifest = {
        s.split("  ")[1]: s.split("  ")[0]
        for s in (PRIOR / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    }

    def source(name):
        relative = "results/" + name + ".csv"
        path = PRIOR / relative
        assert norm_sha(path) == manifest[relative]
        with path.open(encoding="utf-8-sig", newline="") as fp:
            return [
                r for r in csv.DictReader(fp) if r["run"] == "diag-control" and r["mode"] == "stock"
            ]

    cols = defaultdict(list)
    for a in source("columns"):
        if a["pol"] == "HH" and a["start"] == "0":
            cols[int(a["GHz"])].append(a)
    fields = {int(a["GHz"]): a for a in source("frequencies")}
    batches = {
        int(a["GHz"]): a for a in source("diagnostic_batches") if a["pol"] == "HH" and a["start"] == "0"
    }
    results = []
    vectors = []
    for f in (8, 9, 10):
        old = sorted(cols[f], key=lambda r: int(r["local"]))
        assert [int(x["angle"]) for x in old] == list(range(256))
        prior = batches[f]
        for name in [
            f"unpatched{f}-s-auto",
            *[f"air{f}t4-" + m for m in ("s-auto", "s-idle", "s-qr", "w-auto", "w-idle", "w-qr")],
        ]:
            folder = RAW / name
            if not (folder / "done.json").is_file():
                continue
            run = read(folder / "worker.json")
            b = next(r for r in run["batches"] if r["pol"] == "HH" and r["start"] == 0)
            idx = b["index"]
            assert b["count"] == 256 and run["dofs"] == int(fields[f]["dofs"])
            proposal = [r for r in run["proposals"] if r["index"] == idx]
            tested = [r for r in run["checks"] if r["index"] == idx]
            assert len(proposal) <= 1 and len(tested) <= 1
            flags = []
            for v in tested:
                for i, (a, val, samp) in enumerate(zip(old, v["checked"], v["sampled"], strict=True)):
                    if val > LIMIT:
                        flags.append(i)
                    vectors.append(
                        dict(
                            run=name,
                            freq=f,
                            angle=i,
                            prior_checked=a["checked"],
                            prior_dimensionless=a["dim"],
                            prior_sample=a["sample"],
                            prior_failed=a["failed"],
                            checked=val,
                            sampled=samp,
                            failed=int(val > LIMIT),
                        )
                    )
            assert flags == ([] if not tested else tested[0]["failures"])
            orig = [i for i, r in enumerate(old) if r["failed"] == "1"]
            assert int(prior["failed"]) == len(orig)
            checked = tested[0]["checked"] if tested else []
            results.append(
                dict(
                    run=name,
                    freq=f,
                    n=run["dofs"],
                    prior=PREV,
                    source="diag-control",
                    prior_field=fields[f]["hash"],
                    field=run["field_sha"],
                    field_equal=run["field_sha"] == fields[f]["hash"],
                    prior_rank=prior["rank"],
                    new_rank=proposal[0]["rank"] if proposal else None,
                    prior_failed=len(orig),
                    prior_angles=display(orig),
                    tested=len(checked),
                    failed=len(flags),
                    failed_angles=display(flags),
                    failed_set_equal=orig == flags if tested else None,
                    cleared=len(set(orig) - set(flags)) if tested else None,
                    new=len(set(flags) - set(orig)) if tested else None,
                    prior_peak=prior["max_checked"],
                    peak=max(checked, default=None),
                    prior_peak_angle=prior["worst_angle"],
                    peak_angle=checked.index(max(checked)) if checked else None,
                    prior_sampled=prior["max_sample"],
                    sampled=max(tested[0]["sampled"]) if tested else None,
                    full_rows=b["n"],
                    passed_rows=proposal[0]["rows"] if proposal else None,
                    prior_leak=prior["q_inactive"],
                    leak=proposal[0]["zero_row_leakage"] if proposal else None,
                    fallback_columns=b["fallback_columns"],
                    through_check_s=b["pre_rejection_s"],
                    retry_s=b["retry_s"],
                )
            )
    write("history/high_band", results)
    write("history/high_band_angles", vectors, zipped=True)
    for r in results:
        print(
            r["run"],
            "prior field match",
            r["field_equal"],
            "failures",
            r["failed"],
            "identical set",
            r["failed_set_equal"],
        )


if __name__ == "__main__":
    history()
