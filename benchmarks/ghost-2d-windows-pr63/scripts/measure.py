"""Run one untimed smoke or the matched, serial A1 B1 B2 A2 set."""

import csv
import ctypes as c
import msvcrt
import subprocess
import sys
import uuid
from ctypes import wintypes as w
from time import perf_counter

import psutil
from common import (
    REVS,
    ROOT,
    SCRIPTS,
    check,
    env,
    git,
    load,
    record,
    settings,
    sha,
    stamp,
    write,
)

MiB = 2**20


class Counters(c.Structure):
    _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [
        (s, c.c_size_t)
        for s in "peak_wset wset peak_paged paged peak_nonpaged nonpaged pagefile peak_pagefile".split()
    ]


kernel = c.WinDLL("kernel32", use_last_error=True)
kernel.OpenProcess.restype = w.HANDLE


def peak_after_exit(handle):
    info = Counters()
    info.cb = c.sizeof(info)
    if kernel.K32GetProcessMemoryInfo(w.HANDLE(handle), c.byref(info), info.cb):
        return info.peak_wset
    return None


def activity():
    idle, k, u = (c.c_ulonglong() for i in range(3))
    assert kernel.GetSystemTimes(c.byref(idle), c.byref(k), c.byref(u))
    return (k.value + u.value - idle.value) * 1e-7


def overlay():
    b = c.create_string_buffer(16)
    assert c.windll.powrprof.PowerGetEffectiveOverlayScheme(b) == 0
    return str(uuid.UUID(bytes_le=b.raw))


def launch(g, out, mode):
    e = env(0, 4)
    e.update(
        GHOST_HMATRIX_EXPERIMENT="standard",
        GHOST_HMATRIX_SHEET_PAIR="separate",
        GHOST_2D_MIRROR_LU="0",
        GHOST_POLYNOMIAL_PAIR="off",
    )
    cmd = [sys.executable, str(SCRIPTS / "sweep.py"), str(out), mode]
    info = dict(
        start=stamp(),
        revision=git(g, "rev-parse", "HEAD"),
        cmd=cmd,
        cwd=g / "ghost_backend",
        env=settings(e),
        power_overlay=overlay(),
        cpu_count=psutil.cpu_count(),
        free_before=psutil.virtual_memory().available,
        hashes={p: sha(SCRIPTS / p) for p in ("measure.py", "common.py", "sweep.py")},
    )
    write(out / "job.json", info)
    samples = []
    handle = None
    with (
        (out / "stdout.txt").open("wb") as stdout,
        (out / "stderr.txt").open("wb") as stderr,
        (out / "samples.csv").open("w", newline="") as trace,
    ):
        writer = csv.writer(trace)
        writer.writerow(
            [
                "perf_counter",
                "wset_bytes",
                "peak_wset_bytes",
                "private_bytes",
                "cpu_seconds",
                "host_busy_seconds",
                "available_bytes",
            ]
        )
        host_start = activity()
        start = perf_counter()
        p = subprocess.Popen(cmd, cwd=g / "ghost_backend", env=e, stdout=stdout, stderr=stderr)
        while p.poll() is None:
            try:
                if handle is None and (out / "pid.json").exists():
                    pid = load(out / "pid.json")["pid"]
                    proc = psutil.Process(pid)
                    assert proc.pid == p.pid or proc.ppid() == p.pid
                    handle = kernel.OpenProcess(0x410, False, pid)
                    if not handle:
                        raise c.WinError(c.get_last_error())
                if handle:
                    mem = proc.memory_info()
                    when = perf_counter()
                    cpu = proc.cpu_times()
                    row = (
                        when,
                        mem.wset,
                        mem.peak_wset,
                        mem.private,
                        cpu.user + cpu.system,
                        activity(),
                        psutil.virtual_memory().available,
                    )
                    writer.writerow(row)
                    samples.append(row)
                    if len(samples) % 50 == 0:
                        trace.flush()
            except psutil.NoSuchProcess:
                pass
            try:
                p.wait(timeout=0.1 if handle else 0.02)
            except subprocess.TimeoutExpired:
                pass
        wall = perf_counter() - start
        host_seconds = activity() - host_start
        post = peak_after_exit(handle) if handle else None
        if handle:
            kernel.CloseHandle(w.HANDLE(handle))
    info.update(
        end=stamp(),
        seconds=wall,
        start_timer=start,
        launcher=p.pid,
        exit=p.returncode,
        post_peak_bytes=post,
        power_overlay_end=overlay(),
        host_busy_seconds=host_seconds,
        samples=len(samples),
    )
    write(out / "process.json", info)
    if p.returncode:
        raise RuntimeError((out / "stderr.txt").read_text(encoding="utf-8")[-2000:])
    final = load(out / "atexit.json")
    assert samples and final["pid"] == pid == load(out / "native.json")["pid"]
    cpu_seconds = final["cpu"]["user"] + final["cpu"]["system"]
    peak = max(post or 0, final["mem"]["peak_wset"], max(r[2] for r in samples))
    assert peak >= max(r[1] for r in samples)
    info.update(
        pid=pid,
        cpu_seconds=cpu_seconds,
        peak_bytes=peak,
        peak_MiB=peak / MiB,
        sampled_MiB=max(r[1] for r in samples) / MiB,
        min_available_MiB=min(r[-1] for r in samples) / MiB,
        other_cpu_percent=100 * (host_seconds - cpu_seconds) / wall / psutil.cpu_count(),
    )
    periods = load(out / "intervals.json")
    for period in periods:
        pts = [r for r in samples if period["start"] <= r[0] <= period["end"]]
        period.update(
            sample_count=len(pts),
            sampled_MiB=max(r[1] for r in pts) / MiB,
            other_cpu_percent=100
            * ((pts[-1][5] - pts[0][5]) - (pts[-1][4] - pts[0][4]))
            / (pts[-1][0] - pts[0][0])
            / psutil.cpu_count(),
        )
    info["frequencies"] = periods
    write(out / "process.json", info)
    return info


def main():
    assert sys.flags.optimize == 0
    mode = sys.argv[1]
    assert mode in ("smoke", "full")
    if mode == "full":
        assert (ROOT / "verification.json").is_file() and (ROOT / "smoke_checks.csv").is_file()
    labels = ["A-smoke", "B-smoke"] if mode == "smoke" else ["A1", "B1", "B2", "A2"]
    for i, label in enumerate(labels):
        g = check(label[0])
        out = ROOT / label
        if (out / "done.json").exists():
            assert load(out / "done.json")["revision"] == REVS[label[0]]
            continue
        out.mkdir(exist_ok=False)
        print(stamp(), label, flush=True)
        success = False
        result = "incomplete"
        try:
            info = launch(g, out, mode)
            check(label[0])
            result = f"{info['seconds']:.3f} s, {info['peak_MiB']:.3f} MiB OS peak"
            assert info["power_overlay"] == info["power_overlay_end"]
            if mode == "full":
                from validate import extract

                summary = extract(out)
                result += f", {summary['count']} fields, {summary['assembly']:.3f} s assembly"
            write(out / "done.json", info)
            success = True
        finally:
            step = (
                labels[i + 1]
                if i + 1 < len(labels)
                else (
                    "Validate smoke and telemetry"
                    if mode == "smoke"
                    else "Compare fields, time and memory"
                )
            )
            record(
                label,
                "python measure.py " + mode,
                result,
                label,
                step if success else "Inspect failure before continuing",
            )
            print(stamp(), result, flush=True)


if __name__ == "__main__":
    with open(ROOT / "measurement.lock", "a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        main()
