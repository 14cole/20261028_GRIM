"""Cross-check unittest discovery and emit only portable test identifiers."""

import re
import sys
from hashlib import sha256
from pathlib import Path

from common import OUT, load, write


def index(results):
    tests = load(OUT / "tests.json")
    inventory = {}
    summary = []
    for t in tests:
        family = "injection" if t["mode"] == "injection" else "solver"
        profile = t["projection"]
        folder = OUT / f"test-{t['mode']}-{profile}"
        stderr = (folder / "stderr.txt").read_text(encoding="utf8")
        names = re.findall(r"^(test_\w+) \(([\w.]+)\)", stderr, re.MULTILINE)
        labels = [
            full if full.endswith("." + method) else full + "." + method for method, full in names
        ]
        assert len(set(labels)) == len(labels) == t["count"]
        assert t["exit"] == 0 and t["status"] == "OK"
        if family == "injection":
            assert sorted(t["tests"]) == sorted(v[0] for v in names)
        assert inventory.setdefault(family, labels) == labels
        summary.append(
            dict(
                mode=t["mode"],
                projection=profile,
                family=family,
                ordered_test_ids_sha256=sha256("\n".join(labels).encode()).hexdigest(),
            )
        )
    write(results / "test-index.json", dict(ordered=inventory, comparisons=summary))
    print(len(summary), "successful configurations.", {k: len(v) for k, v in inventory.items()})


def fixtures(results):
    """Test the recording and dense comparison code in a single separate process."""
    import unittest

    suite = unittest.defaultTestLoader.loadTestsFromNames(["test_trials", "test_metrics"])
    ids = []

    class Record(unittest.TextTestResult):
        def addSuccess(self, test):
            ids.append(test.id())
            super().addSuccess(test)

    outcome = unittest.TextTestRunner(verbosity=2, resultclass=Record).run(suite)
    if not outcome.wasSuccessful() or len(set(ids)) != outcome.testsRun or not ids:
        raise SystemExit("Recorder fixture suite failed.")
    write(results / "recorder-tests.json", dict(success=ids, executions=outcome.testsRun))


if __name__ == "__main__":
    if sys.argv[2:] == ["--fixtures"]:
        fixtures(Path(sys.argv[1]))
    else:
        index(Path(sys.argv[1]))
