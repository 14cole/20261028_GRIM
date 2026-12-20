"""Native Windows follow-up on descendant CPU and working sets.
This collector never changes job limits, dispatch settings or solver code.
"""

import argparse
from collections import Counter
import ctypes as ct
from ctypes import wintypes as w
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import time

import psutil

from config import (
    ROOT,
    RAW,
    check,
    setup_job,
    read,
    dump,
    sha,
    fingerprint_inputs,
    environment,
)
from runner import kernel, stamp, final_counters, overlay, total_cpu, scratch


def selection(kind):
    cases = ("tiled4", "wideasymP3", "widebig640")
    for i in range(1, 7 if kind == "time" else 2):
        for plan in ("13-tile", "21-priority"):
            series = read(ROOT / "plans" / (plan + str(i) + ".json"))
            for j in series:
                if j["key"] in cases or (
                    kind == "stacks"
                    and j["key"] in ("tiled1", "wideinner100")
                    and j["arm"] == "R"
                ):
                    assert (
                        j["profile"] == "plain"
                        and not j.get("seed")
                        and not j.get("draws")
                    )
                    assert j["rhs"] == "auto" and j["mode"] == "standard"
                    yield j


def watch(folder, cmd, work, env):
    sessions = {}
    traces = []
    dropped = Counter()

    def register(obj):
        if obj.pid in sessions:
            return
        # A retained native handle provides final CPU times after the worker exits.
        handle = kernel.OpenProcess(0x410, False, obj.pid)
        if not handle:
            dropped[str(ct.get_last_error())] += 1
            return
        sessions[obj.pid] = dict(
            process=obj,
            handle=handle,
            first=time.perf_counter() - zero,
            slot=len(sessions),
        )

    def values(obj):
        rec = sessions[obj.pid]
        x = final_counters(rec["handle"])
        rec.update(x)
        return x["user_s"] + x["system_s"]

    def snap(parent):
        start = time.perf_counter()
        for obj in parent.children(recursive=True):
            register(obj)
        totals = Counter()
        c = 0
        parent_cpu = 0
        active = []
        for pid, rec in sessions.items():
            proc = rec["process"]
            cpu = values(proc)
            c += cpu
            if pid == parent.pid:
                parent_cpu = cpu
            try:
                if not proc.is_running():
                    continue
                mem = proc.memory_info()
                io = proc.io_counters()
                nt = proc.num_threads()
            except psutil.NoSuchProcess:
                continue
            rec["last"] = time.perf_counter() - zero
            active.append([rec["slot"], cpu, mem.wset, mem.private, nt])
            for key, value in (
                ("rss", mem.wset),
                ("private", mem.private),
                ("commit", mem.pagefile),
                ("nt", nt),
                ("read", io.read_bytes),
                ("write", io.write_bytes),
            ):
                totals[key] += value
            if pid == parent.pid:
                totals["pid_rss"] = mem.wset
                totals["pid_private"] = mem.private
        traces.append(
            dict(
                t=start - zero,
                parent=parent_cpu,
                cpu=c,
                child_cpu=c - parent_cpu,
                alloc_free=psutil.virtual_memory().available,
                busy=total_cpu() - busy,
                scratch=scratch(folder / "scratch"),
                elapsed=time.perf_counter() - start,
                active=active,
                **totals,
            )
        )

    begin = stamp()
    with (folder / "out.txt").open("xb") as f, (folder / "err.txt").open("xb") as g:
        busy = total_cpu()
        zero = time.perf_counter()
        pilot = subprocess.Popen(cmd, cwd=work, env=env, stdout=f, stderr=g)
        parent = None
        try:
            while pilot.poll() is None:
                try:
                    if parent is None and (folder / "pid.json").exists():
                        pid = read(folder / "pid.json")["pid"]
                        obj = psutil.Process(pid)
                        assert obj.pid == pilot.pid or obj.ppid() == pilot.pid
                        register(obj)
                        assert obj.pid in sessions
                        parent = obj
                    if parent is not None:
                        snap(parent)
                except psutil.NoSuchProcess:
                    pass
                try:
                    pilot.wait(timeout=0.050 if parent is not None else 0.015)
                except subprocess.TimeoutExpired:
                    pass
            wall = time.perf_counter() - zero
            for rec in sessions.values():
                values(rec["process"])
        finally:
            if pilot.poll() is None:
                pilot.wait()
            for rec in sessions.values():
                kernel.CloseHandle(w.HANDLE(rec.pop("handle")))
                rec.pop("process")
        dump(folder / "samples.json", traces)
        result = dict(
            start=begin,
            end=stamp(),
            wall_s=wall,
            zero=zero,
            code=pilot.returncode,
            records=list(sessions.values()),
            missed_opens=dict(dropped),
        )
        dump(folder / "tree.json", result)
    if result["code"]:
        print((folder / "err.txt").read_text(encoding="utf8", errors="replace")[-1300:])
        pilot.check_returncode()
    assert sessions and traces
    return result


def execute(kind, j):
    assert os.name == "nt" and sys.platform == "win32" and __debug__
    folder = RAW / "tree" / kind / j["label"]
    tree = check(setup_job(j))
    old = RAW / j["label"]
    previous = read(old / "done.json")
    assert previous["job"] == j and not previous["exit"]
    assert previous["inputs"] == fingerprint_inputs()
    name = "stack_worker" if kind == "stacks" else "worker"
    script = ROOT / "scripts" / (name + ".py")
    sig = dict(
        kind=kind,
        job=j,
        controller=sha(Path(__file__)),
        script=sha(script),
        inputs=fingerprint_inputs(),
    )
    if (folder / "done.json").exists():
        assert read(folder / "done.json")["signature"] == sig
        return
    assert not folder.exists(), folder.name
    temp = folder / "scratch"
    temp.mkdir(parents=True)
    dump(folder / "job.json", sig)
    env = environment(j)
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    mode = overlay()
    print(stamp(), kind, j["label"], flush=True)
    result = watch(
        folder,
        [sys.executable, "-B", str(script), str(folder)],
        tree / "tools/GHOST/ghost_backend",
        env,
    )
    meta = read(folder / "meta.json")
    worker = read(folder / "worker.json")
    assert (
        worker["job"] == j
        and worker["backend"] == previous["backend"] == "cpu_compressed"
    )
    assert (
        worker["gate"] and meta["quality_gate"]["passed"] and worker["observer_s"] == 0
    )
    assert read(folder / "options.json") == read(old / "options.json")
    assert read(folder / "input.json") == read(old / "input.json")
    assert read(folder / "native.json")["sha256"] == read(old / "native.json")["sha256"]
    assert mode == overlay() and fingerprint_inputs() == sig["inputs"]
    check(tree)
    valid = worker["field_sha"] == previous["field"]
    data = dict(
        signature=sig,
        overlay=mode,
        same_field=valid,
        worker=worker["field_sha"],
        samples=sha(folder / "samples.json"),
        tree=sha(folder / "tree.json"),
        traces=sha(folder / "stacks.jsonl") if kind == "stacks" else None,
    )
    dump(folder / "done.json", data)
    print(
        stamp(),
        f"{result['wall_s']:.3f}s wall",
        len(result["records"]),
        "processes",
        "field match",
        valid,
        "missed handles",
        result["missed_opens"],
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=("stacks", "time"))
    p.add_argument("--job", nargs="+")
    a = p.parse_args()
    with (RAW / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        plan = list(selection(a.kind))
        assert len(plan) == (54 if a.kind == "time" else 11)
        if a.job:
            assert set(a.job) <= {v["label"] for v in plan}
        for spec in plan:
            if not a.job or spec["label"] in a.job:
                execute(a.kind, spec)
