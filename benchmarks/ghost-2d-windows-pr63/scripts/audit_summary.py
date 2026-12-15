"""Verify completed unit-test logs and each same-mesh all-row audit."""

import csv
import json
import math
import re
from pathlib import Path

from common import REVS, ROOT, check, env, load, settings, sha, write


def table(p, rows):
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def review():
    tests = {}
    audits = []
    batches = []
    native = {}
    cases = {"foil2": (1.35, 1), "bridge60": (1.0, 1), "sheet40": (1.0, 3)}
    for key in REVS:
        g = check(key)
        n = load(ROOT / (key + "-native") / "native.json")
        assert Path(n["dll"]).is_relative_to(g) and sha(Path(n["dll"])) == n["sha256"]
        native[key] = n
        for p in (0, 1):
            label = f"{key}-tests{p}"
            d = ROOT / label
            job = load(d / "done.json")
            assert (
                job["exit"] == 0 and job["revision"] == REVS[key] and job["env"] == settings(env(p))
            )
            txt = (d / "stderr.txt").read_text(encoding="utf-8")
            passed = re.findall(r"^(test_\S+ .+?) \.\.\. ok$", txt, re.M)
            assert len(passed) == int(re.search(r"Ran (\d+) tests", txt)[1]) == len(set(passed))
            assert txt.strip().endswith("OK")
            tests[label] = passed
            for case, (freq, order) in cases.items():
                label = f"{key}-{case}-{p}"
                d = ROOT / label
                job = load(d / "done.json")
                assert (
                    job["exit"] == 0
                    and job["revision"] == REVS[key]
                    and job["env"] == settings(env(p))
                )
                data = load(d / "stdout.txt")
                assert data["case"] == case and data["degree"] == order and data["threads"] == 1
                assert data["experiment"] == "standard"
                checks = data["checks"]
                assert all(x["rows"] == data["dofs"] and x["columns"] > 0 for x in checks)
                assert sum(x["columns"] for x in checks) == 144
                assert all(
                    math.isfinite(x[v]) and x[v] >= 0
                    for x in checks
                    for v in ("physical", "equilibrated", "relative_solution_l2")
                )
                rel = data["relative_peak_error"]
                assert set(rel) == {"VV", "HH"} and all(0 <= v <= 1e-10 for v in rel.values())
                assert all(max(x["physical"], x["equilibrated"]) <= 1e-12 for x in checks)
                base = dict(
                    revision=key, projection=p, case=case, GHz=freq, degree=order, dofs=data["dofs"]
                )
                batches.extend(dict(**base, batch=i + 1, **x) for i, x in enumerate(checks))
                audits.append(
                    dict(
                        **base,
                        physical=max(x["physical"] for x in checks),
                        equilibrated=max(x["equilibrated"] for x in checks),
                        solution_L2=max(x["relative_solution_l2"] for x in checks),
                        VV=rel["VV"],
                        HH=rel["HH"],
                        inverse_max_rank=data["inverse_max_rank"],
                        sheet_pair=data.get("sheet_pair", ""),
                        fallback=data.get("tm_fallback", ""),
                        stderr_nonempty=(d / "stderr.txt").stat().st_size > 0,
                        raw_hash=sha(d / "stdout.txt"),
                    )
                )
    assert (
        native["A"]["sha256"] == native["B"]["sha256"]
        and native["A"]["blas"] == native["B"]["blas"]
    )
    for k in REVS:
        assert tests[k + "-tests0"] == tests[k + "-tests1"]
    assert set(tests["A-tests0"]) <= set(tests["B-tests0"])
    report = dict(
        counts={k: len(x) for k, x in tests.items()},
        extra_tests=sorted(set(tests["B-tests0"]) - set(tests["A-tests0"])),
        identical_audit_json={
            case: len({r["raw_hash"] for r in audits if r["case"] == case}) == 1 for case in cases
        },
    )
    table(ROOT / "audit.csv", audits)
    table(ROOT / "all_rows.csv", batches)
    write(ROOT / "verification.json", report)
    print(json.dumps(report, indent=2))
    return audits


if __name__ == "__main__":
    review()
