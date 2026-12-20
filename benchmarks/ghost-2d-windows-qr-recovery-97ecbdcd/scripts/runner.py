"""Serial native Windows launcher. The controller measures one complete child at a time."""

import argparse
import csv
import ctypes as ct
import datetime
import msvcrt
import subprocess
import sys
import time
import uuid
from ctypes import wintypes as w
from pathlib import Path

import psutil

from config import (
    CONTROL,
    EVIDENCE,
    MAIN,
    PREV,
    RAW,
    ROOT,
    check,
    dump,
    environment,
    fingerprint_inputs,
    read,
    setup_job,
    sha,
)


class Memory(ct.Structure):
    _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [
        (s, ct.c_size_t)
        for s in "peak_rss rss peak_pp pp peak_nonpaged nonpaged pagefile peak_pagefile".split()
    ]


kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.OpenProcess.restype = w.HANDLE
MiB = 1024**2


def overlay():
    b = ct.create_string_buffer(16)
    assert ct.windll.powrprof.PowerGetEffectiveOverlayScheme(b) == 0
    return str(uuid.UUID(bytes_le=b.raw))


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")


def total_cpu():
    a, b, c = (ct.c_uint64() for _ in range(3))
    assert kernel.GetSystemTimes(ct.byref(a), ct.byref(b), ct.byref(c))
    return (b.value + c.value - a.value) * 1e-7


def final_counters(handle):
    times = [ct.c_uint64() for _ in range(4)]
    assert kernel.GetProcessTimes(w.HANDLE(handle), *[ct.byref(v) for v in times])
    info = Memory()
    info.cb = ct.sizeof(info)
    assert kernel.K32GetProcessMemoryInfo(w.HANDLE(handle), ct.byref(info), info.cb)
    return dict(
        system_s=times[2].value * 1e-7,
        user_s=times[3].value * 1e-7,
        rss_peak=info.peak_rss,
        commit_peak=info.peak_pagefile,
        faults=info.faults,
    )


def scratch(p):
    try:
        return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    except FileNotFoundError:
        return 0


def execute(j):
    def inputs():
        return fingerprint_inputs()

    label = j["label"]
    assert label.replace("-", "").isalnum()
    where = RAW / label
    assert not where.exists(), f"Inspect unfinished {label} before resuming"
    tree = check(setup_job(j))
    work = tree / "tools" / "GHOST" / "ghost_backend"
    env = environment(j)
    temp = where / "scratch"
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    info = dict(
        job=j,
        revision=MAIN,
        evidence=PREV,
        inputs=inputs(),
        overlay=overlay(),
        env={k: v for k, v in env.items() if k.startswith(("GHOST_", "OMP_", "OPENBLAS_", "MKL_"))},
        logical=psutil.cpu_count(),
        free_before=psutil.virtual_memory().available,
    )
    where.mkdir()
    temp.mkdir()
    dump(where / "job.json", info)
    samples = []
    handle = None
    print(stamp(), label, flush=True)
    with (where / "out.txt").open("wb") as stdout, (where / "err.txt").open("wb") as stderr:
        info["start"] = stamp()
        busy0 = total_cpu()
        t0 = time.perf_counter()
        p = subprocess.Popen(
            [sys.executable, "-B", str(ROOT / "scripts" / "worker.py"), str(where)],
            cwd=work,
            env=env,
            stdout=stdout,
            stderr=stderr,
        )
        try:
            while p.poll() is None:
                try:
                    if not handle and (where / "pid.json").exists():
                        pid = read(where / "pid.json")["pid"]
                        child = psutil.Process(pid)
                        assert pid == p.pid or child.ppid() == p.pid
                        handle = kernel.OpenProcess(0x410, False, pid)
                        if not handle:
                            raise ct.WinError(ct.get_last_error())
                    if handle:
                        ti = time.perf_counter()
                        mi = child.memory_info()
                        cpu = child.cpu_times()
                        io = child.io_counters()
                        samples.append(
                            [
                                ti - t0,
                                cpu.user + cpu.system,
                                mi.wset,
                                mi.private,
                                mi.peak_wset,
                                mi.peak_pagefile,
                                mi.num_page_faults,
                                io.read_bytes,
                                io.write_bytes,
                                child.num_threads(),
                                total_cpu() - busy0,
                                psutil.virtual_memory().available,
                                scratch(temp),
                            ]
                        )
                except psutil.NoSuchProcess:
                    pass
                try:
                    p.wait(timeout=0.1 if handle else 0.015)
                except subprocess.TimeoutExpired:
                    pass
            wall = time.perf_counter() - t0
            busy = total_cpu() - busy0
            info.update(
                end=stamp(),
                start_timer=t0,
                wall_s=wall,
                host_busy_s=busy,
                exit=p.returncode,
                launcher=p.pid,
            )
            if handle:
                info.update(final_counters(handle))
        finally:
            if handle:
                kernel.CloseHandle(w.HANDLE(handle))
            if p.poll() is None:
                p.wait()
    with (where / "samples.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(
            "offset_s cpu_s rss private peak_rss peak_commit faults read_bytes write_bytes threads host_busy_s available scratch_bytes".split()
        )
        writer.writerows(samples)
    dump(where / "process.json", info)
    if p.returncode:
        detail = (where / "err.txt").read_text(encoding="utf8")
        # Record the unaccepted invocation and release the next independent case.
        if (
            j.get("expect_condition")
            and "Quality gate failed" in detail
            and "condition" in detail.lower()
        ):
            dump(
                where / "rejection.json",
                dict(job=j, detail=detail.strip().splitlines()[-1], record=info),
            )
            print(stamp(), label, "strict rejection", detail.strip().splitlines()[-1], flush=True)
            return
        raise RuntimeError(detail[-2400:])
    assert handle and samples and info["overlay"] == overlay()
    exit_info = read(where / "exit.json")
    worker = read(where / "worker.json")
    assert pid == worker["pid"] == exit_info["pid"]
    assert worker["job"] == j
    cpu = info["system_s"] + info["user_s"]
    assert info["rss_peak"] >= max(exit_info["mem"]["peak_wset"], max(r[4] for r in samples))
    # On some systems an exited-process query no longer has a nonzero pagefile counter.
    peak = max(info["commit_peak"], exit_info["mem"]["peak_pagefile"], max(r[5] for r in samples))
    info.update(
        pid=pid,
        cpu_s=cpu,
        samples=len(samples),
        peak_MiB=info["rss_peak"] / MiB,
        peak_commit_MiB=peak / MiB,
        peak_private_sample_MiB=max(r[3] for r in samples) / MiB,
        free_low_MiB=min(r[11] for r in samples) / MiB,
        scratch_peak=max(r[12] for r in samples),
        scratch_final=scratch(temp),
        other_pct=100 * (busy - cpu) / wall / info["logical"],
        backend=worker["backend"],
        field=worker["field_sha"],
        solution=[b["solution"] for b in worker["batches"]],
    )
    if j["profile"] == "plain" and "steps" in j:
        info["same_field"] = all(
            step["field"] == read(RAW / spec["capture"] / "done.json")["field"]
            for spec, step in zip(j["steps"], read(where / "intervals.json"), strict=True)
        )
        assert all(
            read(RAW / spec["capture"] / "input.json") == read(where / spec["label"] / "input.json")
            for spec in j["steps"]
        )
    elif j["profile"] == "plain" and not j.get("expect_condition"):
        name = j["capture"]
        ref = read(RAW / name / "done.json")
        info["capture"] = name
        info["same_field"] = info["field"] == ref["field"]
        assert read(where / "input.json") == read(RAW / name / "input.json")
    check(tree)
    assert info["inputs"] == inputs()
    dump(where / "done.json", info)
    msg = (
        f"{stamp()} {label} {wall:.3f}s wall, {cpu:.3f}s CPU, {info['peak_MiB']:.2f} MiB, "
        f"{info['peak_commit_MiB']:.2f} MiB committed, {info['backend']}"
    )
    if info.get("same_field") is False or info.get("same_solution") is False:
        msg += " DIFFERENT"
    print(msg, flush=True)
    with (RAW / "jobs.log").open("a", encoding="utf8") as f:
        print(msg, file=f)


def run(plan, only=None):
    check(CONTROL)
    check(EVIDENCE)
    jobs = read(plan)
    keys = set()
    for j in jobs:
        k = j["label"]
        assert k.isascii() and k not in keys and k.replace("-", "").isalnum()
        keys.add(k)
        if only and k not in only:
            continue
        folder = RAW / k
        if j.get("expect_condition") and (folder / "rejection.json").exists():
            assert read(folder / "rejection.json")["job"] == j
            continue
        if (folder / "done.json").is_file():
            previous = read(folder / "done.json")
            assert previous["job"] == j and previous["exit"] == 0
            assert previous["inputs"] == fingerprint_inputs()
            continue
        if j["profile"] == "lu":
            assert all((RAW / name / "done.json").exists() for name in j["sources"])
        if j["profile"] == "plain" and "steps" in j:
            assert all((RAW / r["capture"] / "done.json").is_file() for r in j["steps"])
        elif j["profile"] == "plain" and not j.get("expect_condition"):
            assert (RAW / j["capture"] / "done.json").is_file()
            assert (RAW / j["ref"] / "done.json").is_file()
        if j.get("mapped"):
            assert (
                sha(RAW / "storage" / "owned_storage.pyd")
                == read(RAW / "storage" / "build.json")["binary_sha256"]
            )
        execute(j)
    assert not only or set(only) <= keys
    print(stamp(), "complete", plan.name, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("plans", type=Path, nargs="+")
    p.add_argument("--jobs", nargs="+")
    opts = p.parse_args()
    RAW.mkdir(exist_ok=True, parents=True)
    with (RAW / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        for plan in opts.plans:
            run(plan, opts.jobs)
