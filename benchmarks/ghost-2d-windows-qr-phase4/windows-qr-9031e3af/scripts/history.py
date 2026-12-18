"""Replay the earlier coatLarge failure before touching the disposable QR worktree."""

import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

from config import CANDIDATE, CONTROL, LIB, MAIN, RAW, ROOT, check, git, sha

FIRST = "1d5501c38f8ac1cfdad332112dba51587b389874"
OLD_LIB = "7ed3b90e782e728984acf33a37ae2e5338391f1f13fc0aa6c6c413113f307369"
HISTORY = ROOT / "results" / "history"
OLD = Path(os.environ["QR_PREVIOUS"]).resolve()


def reproduce():
    original, alt = [Path(os.environ[k]).resolve() for k in ("QR_ORIGINAL", "QR_ORIG_B")]
    assert git(original, "rev-parse", "HEAD") == git(alt, "rev-parse", "HEAD") == FIRST
    check(CONTROL)
    assert git(CANDIDATE, "rev-parse", "HEAD") == MAIN
    assert not git(CANDIDATE, "status", "--porcelain", "--untracked-files=all")
    for line in (OLD / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines():
        h, f = line.split("  ", 1)
        assert sha(OLD / f) == h
    for folder, tag, a, b in [
        ("original", "old-harness", original, alt),
        ("baseline", "baseline-harness", CONTROL, CANDIDATE),
    ]:
        work = RAW / tag
        work.mkdir(parents=True)
        shutil.copytree(OLD / "scripts", work / "scripts")
        for f in ("manifest.json", "snapshots.json", "requirements.txt"):
            shutil.copy2(OLD / f, work / f)
        if folder == "baseline":
            for name in ("config.py", "job.py", "records.py", "review.py"):
                file = work / "scripts" / name
                text = (
                    file.read_bytes()
                    .replace(FIRST.encode(), MAIN.encode())
                    .replace(OLD_LIB.encode(), LIB.encode())
                )
                file.write_bytes(text)
        env = dict(os.environ, FIT_CONTROL=str(a), FIT_CANDIDATE=str(b), FIT_RAW=str(RAW / folder))
        for args in (
            ["measure.py", "--rhs", "auto", "--phase", "audit", "--cases", "coatLarge"],
            ["collect.py", "results", "--partial"],
            ["review.py", "--partial", "results"],
        ):
            subprocess.run(
                [sys.executable, "-B", "scripts/" + args[0], *args[1:]], env=env, cwd=work, check=True
            )


def export():
    HISTORY.mkdir(exist_ok=True, parents=True)
    for name, folder in (("original", "old-harness"), ("baseline", "baseline-harness")):
        src = RAW / folder / "results"
        for f in [
            "accuracy.csv",
            "runs.csv",
            "batches.csv",
            "columns.csv.gz",
            "reference.csv",
            "environment.json",
            "fields.csv",
            "factors.csv",
            "settings.json",
        ]:
            shutil.copy2(src / f, HISTORY / (name + "-" + f))
    import gzip

    def readcols(p):
        with gzip.open(p, "rt", encoding="utf8", newline="") as fp:
            return [r for r in csv.DictReader(fp) if r["case"] == "coatLarge" and r["rhs"] == "auto"]

    tables = [
        readcols(p)
        for p in [
            OLD / "results" / "columns.csv.gz",
            HISTORY / "original-columns.csv.gz",
            HISTORY / "baseline-columns.csv.gz",
        ]
    ]
    assert len(tables[0]) == 2888
    for name, table in zip(("previous", "original", "baseline"), tables, strict=True):
        print(
            name,
            "identical column rows vs first",
            sum(a == b for a, b in zip(tables[0], table, strict=True)),
        )
    for name, folder in (("original", "old-harness"), ("baseline", "baseline-harness")):
        for f in ("accuracy.csv", "runs.csv", "batches.csv", "fields.csv"):
            assert (HISTORY / f"{name}-{f}").read_bytes() == (RAW / folder / "results" / f).read_bytes()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    if "--export" not in sys.argv:
        reproduce()
    export()
