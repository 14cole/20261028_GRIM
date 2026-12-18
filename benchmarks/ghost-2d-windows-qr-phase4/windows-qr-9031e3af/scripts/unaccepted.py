"""Compact the original, unsuccessful attempts without retaining private paths."""

import hashlib
import os
from pathlib import Path

from tables import write
from verify import read


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def export(raw):
    rows = []
    for pattern in ("declined-*", "failed-tile-*", "interactions/empty-frames/*"):
        for p in sorted(raw.glob(pattern)):
            if not p.is_dir():
                continue
            r = read(p / "job.json")["job"]
            v = dict(
                label=r["label"],
                profile=r["profile"],
                threads=r["threads"],
                snapshot=read(p / "input.json")["snapshot_sha256"],
                job_sha256=sha(p / "job.json"),
                exit_sha256=sha(p / "exit.json"),
            )
            if pattern.startswith("interactions/"):
                record = read(p / "summary.json")
                assert not record["events"] and all(
                    int(x["interaction_lists"]) for x in record["metadata"]
                )
                worker = read(p / "worker.json")
                assert worker["field_sha"] == read(raw / r["label"] / "worker.json")["field_sha"]
                v.update(
                    outcome="empty observer",
                    field_match=True,
                    expected_lists=sum(int(x["interaction_lists"]) for x in record["metadata"]),
                    observed=0,
                    evidence_sha256=sha(p / "summary.json"),
                    initial_observer_sha256=sha(p.parent / "interaction_lists.py"),
                    solver_s=worker["solver_s"],
                )
            else:
                log = read(p / "process.json")
                message = (p / "err.txt").read_text(encoding="utf8").strip().splitlines()[-1]
                assert log["job"] == r and log["exit"] and not (p / "done.json").is_file()
                assert message.startswith(
                    (
                        "TypeError: object of type 'NoneType' has no len()",
                        "MemoryError: The multi_region 2-D solve requires",
                    )
                )
                assert "/" not in message and "\\" not in message
                v.update(
                    outcome="memory admission" if message.startswith("Memory") else "tiled observer",
                    return_code=log["exit"],
                    message=message,
                    start_utc=log["start"],
                    finish_utc=log["end"],
                    process_s=log["wall_s"],
                    cpu_s=log["user_s"] + log["system_s"],
                    peak_working_set=log["rss_peak"],
                    peak_commit=log["commit_peak"],
                    evidence_sha256=sha(p / "process.json"),
                    stderr_sha256=sha(p / "err.txt"),
                    initial_observer_sha256=log["inputs"]["observer.py"],
                )
            rows.append(v)
    if rows:
        write("review/unaccepted", rows)
    print(len(rows), "incomplete attempts retained separately")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    export(Path(os.environ["QR_RAW"]))
