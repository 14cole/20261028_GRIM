"""Reduce a verified run directory to portable tables. Review the files before sharing."""

import csv
import json

from audit_summary import table
from common import REVS, ROOT, load, write


def rows(filename):
    with (ROOT / filename).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def project(row, keys):
    return {key: row[key] for key in keys.split()}


def main():
    dest = ROOT / "compact"
    dest.mkdir(exist_ok=True)
    data = load(ROOT / "analysis.json")
    native = load(ROOT / "A1" / "native.json")
    host = load(ROOT / "host.json")
    summary = dict(
        commits=REVS,
        order=[x["run"] for x in data["runs"]],
        host=project(host, "CPU OS InstalledBytes Build Scheme"),
        runtime=project(
            native,
            "python numpy scipy psutil runner_sha256 geometry_sha256 extended_cluster_limit projection sheet_pairing experiment",
        ),
        dll=dict(name="ghost_far.dll", sha256=native["sha256"], exports=native["symbols"]),
        blas=[
            project(pool, "internal_api version architecture threading_layer num_threads")
            for pool in native["blas"]
        ],
        timing_environment=native["env"],
        tests=load(ROOT / "verification.json"),
        diagnostics={key: value for key, value in data["diagnostics"].items() if key != "stderr"},
        smoke={},
    )
    assert not any(data["diagnostics"]["stderr"].values()), "Review sweep stderr before exporting"
    for label in ("A-smoke", "B-smoke"):
        p = ROOT / label
        job = load(p / "process.json")
        record = load(p / "summary.json")
        summary["smoke"][label] = dict(
            seconds=job["seconds"],
            peak_MiB=job["peak_MiB"],
            assembly_s=record["assembly"],
            factorization_s=record["rows"][0]["factorization_s"],
            fields=record["count"],
            field_sha256=record["sha256"],
        )
    write(dest / "summary.json", summary)
    for name in (
        "runs",
        "stages",
        "paired",
        "work",
        "telemetry",
        "retries",
        "audit",
        "all_rows",
        "field_checks",
        "smoke_checks",
    ):
        table(dest / (name + ".csv"), rows(name + ".csv"))
    timed = []
    for job in data["runs"]:
        for r in load(ROOT / job["run"] / "summary.json")["rows"]:
            out = project(
                r,
                "run GHz panels dofs seconds assembly_s factorization_s solve_s sampled_MiB internal_50ms_MiB background_pct quality_pass backend residual sampled_row_error sampled_backward_error",
            )
            out.update(
                {
                    key + "_s": r["stages"][key]
                    for key in ("linear_solve", "rhs_compression", "hmatrix_assembly")
                }
            )
            out["max_accepted_backward"] = max(f["max_backward_error"] for f in r["factors"])
            out["warnings"] = json.dumps(r["warnings"], ensure_ascii=False)
            timed.append(out)
    table(dest / "timings.csv", timed)
    print("Wrote tables to", dest)


if __name__ == "__main__":
    main()
