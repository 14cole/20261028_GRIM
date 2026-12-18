"""Read live headroom or export the retained pre-launch readings.

This helper never launches a solver or substitutes for its own admission check.
"""

import argparse
import datetime
import os
import sys
from pathlib import Path

from tables import write


def probe():
    import psutil

    sys.path.insert(0, str(Path(os.environ["QR_BASE"]) / "tools" / "GHOST"))
    from ghost_backend.execution.memory import (
        windows_available_commit_bytes,
        windows_system_commit,
    )

    metrics = windows_system_commit()
    commit = min(metrics["limit_bytes"] - metrics["committed_bytes"], windows_available_commit_bytes())
    print(
        datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "available physical GiB",
        psutil.virtual_memory().available / 2**30,
        "commit headroom GiB",
        commit / 2**30,
    )


def emit(raw):
    rows = []
    for line in (raw / "headroom-10.txt").read_text(encoding="utf-8-sig").splitlines():
        when, p, c, decision, *policy = line.split()
        assert datetime.datetime.fromisoformat(when).utcoffset() == datetime.timedelta(0)
        threshold = float(policy[0]) if policy else 15.38
        assert len(policy) <= 1 and decision == str(min(float(p), float(c)) >= threshold)
        rows.append(
            dict(
                utc=when,
                available_GiB=float(p),
                commit_headroom_GiB=float(c),
                scheduling_check_GiB=threshold,
                above_check=decision,
            )
        )
    assert rows and rows == sorted(rows, key=lambda v: v["utc"])
    write("review/headroom", rows)
    print(len(rows), "pre-launch readings")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--export", action="store_true")
    if cli.parse_args().export:
        emit(Path(os.environ["QR_RAW"]))
    else:
        probe()
