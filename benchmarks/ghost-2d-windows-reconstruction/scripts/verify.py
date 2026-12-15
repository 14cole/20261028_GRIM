"""Run GHOST's existing unittest suite plus isolated recovery experiments."""

import msvcrt
import re
import subprocess
import sys
import time
from pathlib import Path

from common import OUT, ROOT, check, env, load, stamp, write


def suite(mode):
    sys.path.insert(0, str(Path.cwd()))
    import unittest

    if mode != "stock":
        from types import SimpleNamespace

        from candidates import install
        from ghost_backend.linalg import sweep

        obs = SimpleNamespace(mode=mode, profile="suite", mark=lambda *args, **kw: None)
        install(obs, sweep)
    tests = unittest.defaultTestLoader.discover("tests")
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    if not result.wasSuccessful():
        raise SystemExit(1)


def run(modes):
    summary = []
    for mode in modes:
        key = "CONTROL" if mode == "stock" else "EXPERIMENT"
        for projection in (0, 1):
            g = check(key)
            name = f"test-{mode}-{projection}"
            source = ROOT / "safety.py" if mode == "injection" else ROOT / "verify.py"
            args = [] if mode == "injection" else ["suite", mode]
            folder = OUT / name
            if (folder / "status.json").exists():
                data = load(folder / "status.json")
                assert data["exit"] == 0
                summary.append(data)
                continue
            folder.mkdir(exist_ok=True)
            print(stamp(), name, flush=True)
            start = time.perf_counter()
            with (
                (folder / "stdout.txt").open("wb") as stdout,
                (folder / "stderr.txt").open("wb") as stderr,
            ):
                rc = subprocess.call(
                    [sys.executable, str(source)] + args,
                    env=env(projection, 1),
                    cwd=g,
                    stdout=stdout,
                    stderr=stderr,
                )
            seconds = time.perf_counter() - start
            check(key)
            output = (folder / "stderr.txt").read_text(encoding="utf-8")
            matches = re.findall(r"Ran (\d+) tests? in [^\n]+\n\s*(OK[^\n]*|FAILED[^\n]*)", output)
            assert matches, output[-1200:]
            count, status = matches[-1]
            result = dict(
                mode=mode,
                projection=projection,
                count=int(count),
                seconds=seconds,
                exit=rc,
                status=status,
            )
            if mode == "injection" and rc == 0:
                result["tests"] = load(OUT / f"injection-{projection}.json")
                assert len(result["tests"]) == result["count"]
            write(folder / "status.json", result)
            summary.append(result)
            print(stamp(), count, status, flush=True)
    write(OUT / "tests.json", summary)
    assert all(r["exit"] == 0 and r["status"].startswith("OK") for r in summary)


if __name__ == "__main__":
    if sys.argv[1] == "suite":
        suite(sys.argv[2])
    else:
        with open(OUT / "measurement.lock", "a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run(sys.argv[1:])
