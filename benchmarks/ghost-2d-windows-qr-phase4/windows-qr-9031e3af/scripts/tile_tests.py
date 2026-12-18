"""Verify untouched H samples, explicit absence of tile samples and incomplete-run accounting."""

import csv
import importlib.util
import time

import numpy as np

from config import LIMIT, RAW, ROOT, norm_sha, read, sha
from metrics import fingerprint
from tables import write
from tiled import prepare


def test():
    loc = prepare("lab") / "scripts" / "observer.py"
    spec = importlib.util.spec_from_file_location("tile_observer", loc)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    results = []
    for name, bad in (("CompressedFactor", False), ("HMatrixFactor", True), ("HMatrixFactor", False)):
        sample = None if bad or name == "CompressedFactor" else np.array([1e-15, LIMIT])
        original = (np.array([1e-14, 1.1e-12]), sample)
        factor = type(
            name, (), dict(solve=lambda *a: None, reconstruction_errors=lambda *a: original)
        )()
        o = m.Observe(RAW, dict(profile="capture"), [0, 1])
        o.enter = time.perf_counter()
        try:
            with o.hook(factor, dict(index=0, check_s=0)):
                e, z = factor.reconstruction_errors(None, np.ones((3, 2)), None)
        except AssertionError:
            assert bad
            outcome = "incomplete H sample rejected"
        else:
            assert not bad and e is original[0] and z is sample and o.checks[0]["failures"] == [1]
            assert o.checks[0]["sampled"] == (sample.tolist() if sample is not None else None)
            outcome = "unaltered return"
        results.append(dict(factor=name, sample_present=sample is not None, outcome=outcome))
    write("tests/tile_guard", results)
    print("Checked the tile observer in three test cases.")


def interrupted():
    items = []
    for failed in RAW.glob("failed-tile-*"):
        state = read(failed / "process.json")
        assert state["exit"] and not (failed / "done.json").exists()
        error = (failed / "err.txt").read_text(encoding="utf-8", errors="replace").strip()
        assert "len(sampled)" in error and "NoneType" in error
        label = state["job"]["label"]
        assert state["inputs"]["observer.py"] == norm_sha(ROOT / "scripts" / "observer.py")
        with (failed / "samples.csv").open(encoding="utf8", newline="") as fp:
            counters = list(csv.DictReader(fp))
        item = {
            k: state[k]
            for k in "start end exit revision wall_s system_s user_s rss_peak commit_peak faults".split()
        }
        item.update(
            run=label,
            kind="failed observer",
            exception=error.splitlines()[-1],
            reason="Tile factor supplied full checks and no distinct H-matrix sample",
            samples=len(counters),
            observer=state["inputs"]["observer.py"],
            error_sha256=sha(failed / "err.txt"),
            replayed=False,
        )
        new = RAW / label
        if (new / "done.json").is_file():
            success = read(new / "done.json")
            w = read(new / "worker.json")
            assert success["exit"] == 0 and state["job"] == success["job"]
            assert read(failed / "input.json") == read(new / "input.json")
            assert read(failed / "options.json") == read(new / "options.json")
            item.update(replayed=True, adapter=success["inputs"]["observer.py"])
            prior = []
            for i in range(len(w["batches"])):
                source = failed / f"{i}-x.npy"
                if not source.exists():
                    continue
                value = np.load(source, allow_pickle=False)
                prior.append(
                    dict(
                        index=i,
                        fingerprint=fingerprint(value),
                        same=fingerprint(value) == w["batches"][i]["solution"],
                    )
                )
            item["partial_vectors"] = prior
        items.append(item)
    if items:
        write("tests/tile_interruptions", items)
        print(
            "Recorded",
            len(items),
            "instrumentation interruptions.",
            sum(v["replayed"] for v in items),
            "replayed.",
        )


if __name__ == "__main__":
    test()
    interrupted()
