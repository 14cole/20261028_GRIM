"""Select the original separate 10 GHz LU for a new private replication.

Do not run on the distributed archive or on a completed or interrupted study.
Changes reference bookkeeping in the private plan only. No solver changes.
"""

import json
import os
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf8"))


def prepare(root, raw):
    assert root.name == "study" and raw == root.parent / "raw" and raw.is_dir()
    assert not (root / "SHA256SUMS.txt").exists() and not (root / "results").exists()
    assert not any(raw.iterdir()), "Select the reference before any jobs in a new study."
    folder = root / "plans"
    originals = folder / "reference"
    marker = originals / "linked.json"
    bindings = read(marker)
    assert list(bindings) == ["air10t1"]
    source = bindings["air10t1"]["reference"]
    assert source == "air10t4-lu"
    new_label = "air10t1-lu"
    p, q = (folder / f for f in ("43-airbudget.json", "44-airtime.json"))
    orig_p, orig_q = (read(originals / f.name) for f in (p, q))
    assert orig_p[:-1] == read(p) and orig_p[-1]["label"] == new_label

    def restore(data):
        n = 0
        for item in data:
            if item.get("ref") == source:
                assert item["threads"] == 1 and item["profile"] == "plain"
                item["ref"] = new_label
                n += 1
        return n

    timings = read(q)
    assert restore(timings) == 32 and timings == orig_q
    seq = root / "sequences" / "one.json"
    jobs = read(seq)
    assert restore(jobs) == 40
    write(p, orig_p)
    write(q, orig_q)
    write(seq, jobs)
    write(marker, {})
    print("The replication requires a new one-thread dense reference at 10 GHz.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    target = Path(os.environ["QR_ROOT"]).resolve()
    assert target == Path(__file__).resolve().parents[1]
    prepare(target, Path(os.environ["QR_RAW"]).resolve())
