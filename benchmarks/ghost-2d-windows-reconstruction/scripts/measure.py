"""Run a single native workload or a serial list of isolated fresh-process jobs."""

import csv
import ctypes as c
import msvcrt
import subprocess
import sys
import uuid
from ctypes import wintypes as w
from time import perf_counter

import native_watch
import psutil
from common import OUT, ROOT, check, env, git, load, record, settings, sha, stamp, write
from watch import external_snapshot, finish_snapshots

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


def launch(g, out, mode, case, profile):
    e = env(int(profile == "projection"), 4)
    e.update(
        GHOST_HMATRIX_EXPERIMENT="standard",
        GHOST_HMATRIX_SHEET_PAIR="separate",
        GHOST_2D_MIRROR_LU="0",
        GHOST_POLYNOMIAL_PAIR="off",
    )
    cmd = [sys.executable, str(ROOT / "worker.py"), str(out), mode, case, profile]
    info = dict(
        start=stamp(),
        revision=git(g, "rev-parse", "HEAD"),
        cmd=cmd,
        cwd=g / "ghost_backend",
        env=settings(e),
        power_overlay=overlay(),
        cpu_count=psutil.cpu_count(),
        free_before=psutil.virtual_memory().available,
        hashes={p.name: sha(p) for p in ROOT.glob("*.py")},
        mode=mode,
        case=case,
        profile=profile,
    )
    write(out / "job.json", info)
    samples = []
    handle = None
    live = None
    jobs = []
    ref = None
    last = -100.0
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
                "faults",
                "read_bytes",
                "write_bytes",
                "reads",
                "writes",
                "threads",
                "ctx_switches",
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
                    if native_watch.enabled(out.name, profile):
                        live = native_watch.start(pid, out)
                if handle:
                    mem = proc.memory_info()
                    when = perf_counter()
                    cpu = proc.cpu_times()
                    total = cpu.user + cpu.system
                    io = proc.io_counters()
                    row = (
                        when,
                        mem.wset,
                        mem.peak_wset,
                        mem.private,
                        total,
                        activity(),
                        mem.num_page_faults,
                        io.read_bytes,
                        io.write_bytes,
                        io.read_count,
                        io.write_count,
                        proc.num_threads(),
                        sum(proc.num_ctx_switches()),
                        psutil.virtual_memory().available,
                    )
                    if ref is None or total - ref[1] > 0.03125:
                        ref = (when, total)
                    elif when - ref[0] >= 0.65 and when - last >= 1.6:
                        jobs.append(external_snapshot(pid, out, len(jobs)))
                        last = when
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
    finish_snapshots(jobs)
    native_watch.finish(live, out)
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
        if len(pts) < 2:
            continue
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


def run(label, mode, case, profile):
    assert label.replace("-", "").replace("_", "").isalnum()
    key = "CONTROL" if mode == "stock" else "EXPERIMENT"
    g = check(key)
    if profile.startswith(("audit-mapped-", "audit-calibration-")):
        import hashlib

        built = load(OUT / "storage" / "build.json")
        assert built["restored_handler"] and built["owned_allocations_released"] == 3
        assert built["binary_sha256"] == sha(OUT / "storage" / "owned_storage.pyd")
        assert (
            built["source_lf_sha256"]
            == hashlib.sha256(
                (ROOT / "owned_storage.c").read_text(encoding="utf8").encode()
            ).hexdigest()
        )
    out = OUT / label
    out.mkdir(exist_ok=False)
    print(stamp(), label, mode, case, profile, flush=True)
    success = False
    result = "incomplete"
    try:
        info = launch(g, out, mode, case, profile)
        check(key)
        result = f"{info['seconds']:.3f} s, {info['peak_MiB']:.3f} MiB OS peak, {info['cpu_seconds']:.3f} CPU s"
        assert info["power_overlay"] == info["power_overlay_end"]
        write(out / "done.json", info)
        success = True
    finally:
        step = "Compare fields, time and memory" if success else "Inspect failure before continuing"
        record(label, f"python measure.py {label} {mode} {case} {profile}", result, label, step)
        print(stamp(), result, flush=True)


def main():
    if sys.argv[1] == "batch":
        for job in load(__import__("pathlib").Path(sys.argv[2])):
            label, mode, case, profile = job
            if (OUT / label / "done.json").exists():
                prior = load(OUT / label / "done.json")
                assert (mode, case, profile) == (prior["mode"], prior["case"], prior["profile"])
                continue
            run(*job)
    else:
        run(*sys.argv[1:])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    with open(OUT / "measurement.lock", "a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        main()
