"""Run the native library checks, unittest suites and dense audits in separate processes."""

import re
import subprocess
import sys
import time
from pathlib import Path

from common import REVS, ROOT, SCRIPTS, check, env, load, record, settings, stamp, write

if sys.argv[1:] not in ([], ["--native-only"]):
    raise SystemExit("Usage: verification.py [--native-only]")
jobs = []
for k in REVS:
    jobs.append(
        (k, "native", 0, [str(SCRIPTS / "common.py"), str(ROOT / f"{k}-native" / "native.json")])
    )
    if sys.argv[1:]:
        continue
    for p in (0, 1):
        jobs.append((k, f"tests{p}", p, ["-m", "unittest", "discover", "-s", "tests", "-v"]))
        for case in ("foil2", "bridge60", "sheet40"):
            jobs.append(
                (
                    k,
                    f"{case}-{p}",
                    p,
                    ["scripts/benchmark_twod_asymmetric.py", case, "audit"]
                    + (["--degree", "3"] if case == "sheet40" else []),
                )
            )
for i, (k, name, p, args) in enumerate(jobs):
    label = k + "-" + name
    out = ROOT / label
    g = check(k)
    if (out / "done.json").exists():
        assert load(out / "done.json")["revision"] == REVS[k]
        continue
    out.mkdir(exist_ok=False)
    e = env(p)
    cmd = [sys.executable] + args
    print(stamp(), label, flush=True)
    job = dict(start=stamp(), cwd=g, cmd=cmd, env=settings(e), revision=REVS[k])
    write(out / "job.json", job)
    start = time.perf_counter()
    with (out / "stdout.txt").open("wb") as stdout, (out / "stderr.txt").open("wb") as stderr:
        rc = subprocess.call(cmd, cwd=g, env=e, stdout=stdout, stderr=stderr)
    job.update(exit=rc, elapsed=time.perf_counter() - start, end=stamp())
    result = "exit " + str(rc)
    success = False
    try:
        if rc == 0:
            if name == "native":
                result = "DLL + BLAS verified, SHA " + load(out / "native.json")["sha256"][:12]
            elif name.startswith("tests"):
                err = (out / "stderr.txt").read_text(encoding="utf-8")
                result = (
                    re.search(r"Ran \d+ tests? in [^\n]+\s+OK[^\n]*", err)
                    .group()
                    .replace("\n", " ")
                )
            else:
                data = load(out / "stdout.txt")
                err = max(max(x["physical"], x["equilibrated"]) for x in data["checks"])
                field = max(data["relative_peak_error"].values())
                assert err <= 1e-12 and field <= 1e-10
                result = f"all-row max {err:.5g}, peak-normalized max {field:.5g}"
            check(k)
            success = True
    finally:
        job.update(result=result)
        write(out / ("done.json" if success else "failed.json"), job)
        step = (
            jobs[i + 1][0] + "-" + jobs[i + 1][1]
            if i + 1 < len(jobs)
            else "Review diagnostics and smoke test"
        )
        record(
            label,
            "projection="
            + str(p)
            + " python "
            + " ".join(Path(x).name if Path(x).is_absolute() else x for x in args),
            result,
            label,
            step if success else "Diagnose failure",
        )
        print(result, flush=True)
    if not success:
        raise SystemExit(rc or 1)
