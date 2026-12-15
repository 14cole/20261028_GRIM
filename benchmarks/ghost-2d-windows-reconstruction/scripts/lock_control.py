"""Synthetic controls for the propagation of a single worker delay.

Run separately from every natural trace and timing. Never delay an OS service,
hold another process or change the memory probe's return value.
"""

import atexit
import builtins
import json
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from common import OUT, ROOT, load, write
from fields import hash_field, read, table
from native_join import join
from telemetry import delta, inside, period, samples

DURATION = 4.5
MARK = 57.015625


def instrument(obs):
    """Preserve the real allocation scope, check, open, release and charge."""
    from ghost_backend.execution import memory_budget as budget
    from ghost_backend.twod import solver

    assert sys.platform == "win32" and obs.mode == "stock" and obs.position == 8
    assert obs.profile in ("lock-inside", "lock-outside")
    assert "open" not in solver.__dict__
    original = budget.construction_allocation
    owned = budget._LOCK._is_owned
    pending = threading.local()
    point = {}
    held = obs.profile == "lock-inside"
    start = time.process_time()

    def single_delay():
        assert "begin" not in point and owned() == held
        point.update(held=held, worker=threading.get_native_id(), begin=time.perf_counter())
        time.sleep(DURATION)
        point["end"] = time.perf_counter()
        assert owned() == held

    def opening(file, *args, **kw):
        if (
            not point
            and getattr(pending, "eligible", False)
            and file == "/sys/fs/cgroup/memory.max"
            and owned()
            and time.process_time() - start >= MARK
        ):
            # Every eligible open is already inside the solver's own lock.
            frame = sys._getframe(1)
            try:
                while frame and frame.f_code.co_name != "cross_approximation":
                    frame = frame.f_back
                if frame is not None:
                    point.update(cpu_at_open_s=time.process_time() - start, line=frame.f_lineno)
                    if held:
                        single_delay()
                    else:
                        pending.due = True
            finally:
                del frame
        return builtins.open(file, *args, **kw)

    @contextmanager
    def allocation(count, context, *args, **kw):
        prev = getattr(pending, "eligible", False)
        pending.eligible = (
            context == "Hierarchical compression samples"
            and threading.current_thread() is not threading.main_thread()
        )
        try:
            with original(count, context, *args, **kw) as observed:
                if getattr(pending, "due", False):
                    pending.due = False
                    single_delay()
                yield observed
        finally:
            pending.eligible = prev

    def finish():
        del solver.open
        budget.construction_allocation = original
        write(obs.out / "delay.json", point)

    budget.construction_allocation = allocation
    solver.open = opening
    atexit.register(finish)


def summarize(folder):
    info = load(folder / "done.json")
    point = load(folder / "delay.json")
    assert info["mode"] == "stock" and info["case"] == "8"
    assert point["held"] == (info["profile"] == "lock-inside")
    a, z = point["begin"], point["end"]
    assert z - a >= DURATION - 0.01 and point["cpu_at_open_s"] >= MARK
    trace = samples(folder)
    block = inside(trace, a, z)
    assert len(block) > 1
    phase = info["frequencies"][0]
    summary = period(folder.name, "air8", phase, block)
    assert phase["start"] < a < z < phase["end"]
    digest = hash_field(read(folder)[0][2])
    native, events = join(
        folder,
        trace,
        [dict(kind=info["profile"], process_offset_s=a - info["start_timer"], elapsed_s=z - a)],
    )
    assert events[0]["kind"] == info["profile"] and events[0]["records"]
    frames = []
    with (folder / "stages.jsonl").open(encoding="utf8") as fp:
        for line in fp:
            item = json.loads(line)
            if not a <= item["t"] <= z:
                continue
            stacks = {s["tid"]: s["frames"] for s in item["stacks"] if s["frames"]}
            owner = stacks.get(point["worker"], [])
            at_entry = at_exit = 0
            for tid, stack in stacks.items():
                if tid == point["worker"]:
                    continue
                file, name, number = stack[0]
                if file == "memory_budget.py" and name == "construction_allocation":
                    at_entry += int(number == 507)
                    at_exit += int(number == 514)
            idle = sum(chain[0] == ["thread.py", "_worker", 90] for chain in stacks.values())
            coordinator = any(["hmatrix.py", "_run", 766] in chain for chain in stacks.values())
            path = sorted(
                {
                    line
                    for chain in stacks.values()
                    for file, fn, line in chain
                    if file == "hmatrix.py" and fn == "_assemble"
                }
            )
            frames.append(
                dict(
                    idle_workers=idle,
                    awaiting_future=coordinator,
                    assembly_calls=path,
                    offset_s=item["t"] - a,
                    stage=item["stages"],
                    worker_delayed=bool(owner and owner[0][1] == "single_delay"),
                    peers_at_entry=at_entry,
                    peers_at_release=at_exit,
                )
            )
    assert frames and any(r["worker_delayed"] for r in frames)
    tail = inside(trace, a + 1.0, z)
    assert len(tail) > 1
    summary.update(
        min_at_lock=min(r["peers_at_entry"] + r["peers_at_release"] for r in frames),
        max_at_lock=max(r["peers_at_entry"] + r["peers_at_release"] for r in frames),
        idle_three=sum(r["idle_workers"] == 3 for r in frames),
        awaiting_future=sum(r["awaiting_future"] for r in frames),
        tail_elapsed_s=delta(tail),
        tail_cpu_s=delta(tail, "cpu_seconds"),
        held=point["held"],
        cpu_at_open_s=point["cpu_at_open_s"],
        trigger_line=point["line"],
        injection_start_s=a - phase["start"],
        duration_s=z - a,
        host_busy_s=delta(block, "host_busy_seconds"),
        delta_rss=int(delta(block, "wset_bytes")),
        delta_private=int(delta(block, "private_bytes")),
        frame_samples=len(frames),
        delayed=sum(r["worker_delayed"] for r in frames),
        three_peers=sum(r["peers_at_entry"] + r["peers_at_release"] == 3 for r in frames),
        native_samples=len(events[0]["records"]),
        native_max_gap_s=native["max_gap_s"],
        process_seconds=info["seconds"],
        process_cpu_s=info["cpu_seconds"],
        peak_MiB=info["peak_MiB"],
        field_sha256=digest,
    )
    print(folder.name, summary["cpu_s"], summary["no_cpu_s"], summary["three_peers"], len(frames))
    counters = [
        {
            **{name: value for name, value in r.items() if name != "perf_counter"},
            "offset_s": r["perf_counter"] - a,
        }
        for r in block
    ]
    return summary, dict(run=folder.name, counters=counters, stages=frames, native=events[0])


def main(dest):
    jobs = load(ROOT.parent / "lock-controls.json")
    assert [p[3] for p in jobs] == ["lock-inside", "lock-outside", "lock-outside", "lock-inside"]
    rows, events = zip(*(summarize(OUT / j[0]) for j in jobs), strict=True)
    table(dest / "lock_controls.csv", rows)
    write(dest / "lock-stacks.json", events)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
