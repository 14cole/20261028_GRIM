"""Replay the ordered manifest, optionally limited to one profile, group or a list of jobs."""

import argparse
import msvcrt
from pathlib import Path

from common import OUT, REVS, load
from measure import run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    select = p.add_mutually_exclusive_group()
    select.add_argument(
        "--profile",
        choices=[
            "diagnose",
            "timing",
            "capture",
            "audit",
            "monitor",
            "projection",
            "memory",
            "admission",
        ],
    )
    select.add_argument("--group", help="Named timing pair group")
    select.add_argument("--jobs", nargs="+")
    args = p.parse_args()
    design = load(args.manifest)
    names = None
    if args.group:
        names = {
            pair[k]
            for pair in design["pairs"]
            if pair["group"] == args.group
            for k in ("control", "candidate")
        }
    if args.jobs:
        names = set(args.jobs)
    if names is not None:
        if not names or names - {j[0] for j in design["jobs"]}:
            p.error("Missing group or invalid job name")
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / "measurement.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        for label, mode, case, profile in design["jobs"]:
            if names is not None and label not in names:
                continue
            if args.profile and args.profile != profile.split("-")[0]:
                continue
            done = OUT / label / "done.json"
            if done.exists():
                info = load(done)
                assert (mode, case, profile, REVS["B"], 0) == (
                    info["mode"],
                    info["case"],
                    info["profile"],
                    info["revision"],
                    info["exit"],
                )
                continue
            run(label, mode, case, profile)


if __name__ == "__main__":
    main()
