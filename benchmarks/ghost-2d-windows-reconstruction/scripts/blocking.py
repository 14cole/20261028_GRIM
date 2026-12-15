"""Read-only checks of sampled Python locations in construction memory checks.

Frame prevalence is not a wall-time estimate. Sampling needs the GIL. Repeated
frames in one thread can refer to different invocations.
"""

import json
import sys
from pathlib import Path

from aggregate import read
from common import OUT
from fields import table


def inspect(sample):
    entries = []
    for thread in sample["stacks"]:
        stack = thread["frames"]
        if not stack or stack[0][0] == "watch.py":
            continue
        module, name, line = stack[0]
        caller = {(file, func, n) for file, func, n in stack}
        owner = (module, name, line) == ("solver.py", "_read_cgroup_int", 1487) and (
            "memory_budget.py",
            "construction_allocation",
            508,
        ) in caller
        contending = (module, name) == ("memory_budget.py", "construction_allocation") and line in (
            507,
            514,
        )
        entries.append((thread["tid"], owner, contending, stack))
    return entries


def detail(sample, ids, anchor):
    result = []
    for tid, owner, peer, stack in inspect(sample):
        name = ids.setdefault(tid, len(ids) + 1) if tid is not None else None
        result.append(
            dict(
                thread=name,
                open_under_lock=owner,
                lock_site=peer,
                frames=[f"{m}:{k}:{n}" for m, k, n in stack[:14]],
            )
        )
    return dict(
        at_s=sample["t"] - anchor,
        cpu_s=sample["cpu"],
        stages=sample["stages"],
        position=sample["position"],
        threads=result,
    )


def scan(output):
    rows = []
    for job in read(output, "runs"):
        if job["profile"].startswith("audit-"):
            continue
        total = assembly = group = blocked = unchanged = same = 0
        peak_low = 0.0
        previous = None
        previous_cpu = None
        with (OUT / job["run"] / "stages.jsonl").open(encoding="utf8") as stream:
            for line in stream:
                total += 1
                if '"hmatrix_assembly"' not in line:
                    previous = None
                    continue
                sample = json.loads(line)
                if "hmatrix_assembly" not in sample["stages"]:
                    previous = None
                    continue
                assembly += 1
                peak_low = max(peak_low, sample["low_cpu_s"])
                if '"_read_cgroup_int"' not in line:
                    previous = None
                    continue
                data = inspect(sample)
                owners = [tid for tid, owner, _, _ in data if owner]
                peers = sum(peer for _, _, peer, _ in data)
                assert len(owners) <= 1
                group += int(bool(owners))
                tid = owners[0] if owners and peers >= 3 else None
                if tid is not None:
                    blocked += 1
                    if tid == previous:
                        same += 1
                        unchanged += int(previous_cpu == sample["cpu"])
                previous = tid
                previous_cpu = sample["cpu"]
        rows.append(
            dict(
                run=job["run"],
                samples=total,
                assembly=assembly,
                open_under_lock=group,
                three_peers=blocked,
                repeat_owner=same,
                repeat_owner_same_cpu=unchanged,
                peak_child_low_s=peak_low,
            )
        )
    table(output / "admission_stacks.csv", rows)
    print({k: sum(r[k] for r in rows) for k in rows[0] if k not in ("run", "peak_child_low_s")})


if __name__ == "__main__":
    scan(Path(sys.argv[1]))
