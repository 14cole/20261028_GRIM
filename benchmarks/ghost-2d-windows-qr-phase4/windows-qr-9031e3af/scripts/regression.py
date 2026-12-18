"""Run the repository tools/GHOST/tests suite in three fresh native processes."""

import argparse
import subprocess
import sys
import time
import unittest
from pathlib import Path

from config import CANDIDATE, CONTROL, RAW, check, dump, environment, read, sha
from tables import write


def launch(mode):
    tree = check(CONTROL if mode == "base" else CANDIDATE)
    where = RAW / "unit" / mode
    where.mkdir(exist_ok=True, parents=True)
    g = tree / "tools" / "GHOST"
    env = {k: v for k, v in environment(1, "standard").items() if not k.startswith("GHOST_")}
    if mode != "base":
        env["GHOST_HMATRIX_SUPPORT_QR"] = "1" if mode == "enabled" else "0"
    env.update(TEMP=str(where), TMP=str(where), TMPDIR=str(where))
    with (where / "log.txt").open("w", encoding="utf8") as fp:
        child = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--child", mode],
            cwd=g,
            env=env,
            stdout=fp,
            stderr=fp,
        )
    check(tree)
    if child.returncode:
        print((where / "log.txt").read_text(encoding="utf8", errors="replace")[-1200:], flush=True)
        raise RuntimeError("Suite runner exited unexpectedly")
    data = read(where / "results.json")
    print(mode, data["counts"], flush=True)
    return data


def child(mode):
    tree = check(CONTROL if mode == "base" else CANDIDATE)
    g = tree / "tools" / "GHOST"
    assert Path.cwd() == g
    sys.path.insert(0, str(g))
    tests = unittest.defaultTestLoader.discover(str(g / "tests"), pattern="test_*.py")
    records = []

    class Collector(unittest.TextTestResult):
        def startTest(self, test):
            self.start = time.perf_counter()
            super().startTest(test)

        def stopTest(self, test):
            status = "passed"
            for attr in ("failures", "errors", "skipped", "expectedFailures", "unexpectedSuccesses"):
                if any(
                    (v[0] if isinstance(v, tuple) else v) is test
                    or getattr(v[0] if isinstance(v, tuple) else v, "test_case", None) is test
                    for v in getattr(self, attr)
                ):
                    status = attr
            records.append(
                dict(
                    mode=mode,
                    test=test.id(),
                    status=status,
                    duration_s=time.perf_counter() - self.start,
                )
            )
            super().stopTest(test)

    report = unittest.TextTestRunner(verbosity=2, resultclass=Collector).run(tests)
    counts = dict(
        tests=report.testsRun,
        passed=sum(v["status"] == "passed" for v in records),
        failed=len(report.failures),
        errors=len(report.errors),
        skipped=len(report.skipped),
        expected_failures=len(report.expectedFailures),
        unexpected_successes=len(report.unexpectedSuccesses),
        success=report.wasSuccessful(),
    )
    assert counts["tests"] == len(records) > 100
    dump(
        RAW / "unit" / mode / "results.json",
        dict(
            mode=mode,
            counts=counts,
            records=records,
            source={p.name: sha(p) for p in sorted((g / "tests").glob("test_*.py"))},
        ),
    )


def run():
    results = [launch(k) for k in ("base", "disabled", "enabled")]
    write("tests/suite", [r for t in results for r in t["records"]])
    write("tests/counts", [dict(mode=t["mode"], **t["counts"]) for t in results])
    write(
        "tests/sources",
        [dict(mode=t["mode"], file=k, sha256=h) for t in results for k, h in t["source"].items()],
    )
    assert results[1]["source"] == results[2]["source"]
    assert set(results[1]["source"]) - set(results[0]["source"]) == {"test_twod_support_qr.py"}
    assert all(results[1]["source"][k] == h for k, h in results[0]["source"].items())
    if not all(t["counts"]["success"] for t in results):
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--child", choices=["base", "disabled", "enabled"])
    a = p.parse_args()
    if a.child:
        child(a.child)
    else:
        run()
