"""Targeted repeats of slow Windows intervals. No clean timing uses this file.

The child samples its own Python frames. A read-only independent helper samples
.NET thread states of exactly that child. Only stage/counter evidence is exported.
"""

import argparse
import msvcrt
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil

from config import (
    PRIOR,
    RAW,
    check,
    dump,
    environment,
    norm_sha,
    read,
    setup,
    setup_job,
    sha,
)

ROOT = RAW / "latency"
SEPARATE = ("storagememory-s-auto", "air9t1-s-auto")
HIGH = (9, 8, 10)
HASHES = {
    "watch.py": "581441d636342c3e875bc4dedee5a6b1e6455d3d81a7f3a1148f83f7387f9ba9",
    "native_watch.py": "23fbf44e4673bcb8372d0e557f77f55b24d3324d8fb24a8cd422418b81764f88",
    "thread-state.ps1": "6a3efc443c09380a85f813d0606b6539f6a2f17b3019571189c03b09612bbae3",
}


def preload():
    for name, h in HASHES.items():
        assert norm_sha(PRIOR / "scripts" / name) == h
    sys.path.insert(0, str(PRIOR / "scripts"))


def child(label):
    folder = ROOT / label
    dump(folder / "pid.tmp", dict(pid=psutil.Process().pid))
    (folder / "pid.tmp").rename(folder / "pid.json")
    from unittest.mock import patch

    import attempt
    import worker

    preload()
    import watch

    prev = RAW / label
    job = read(prev / "done.json")["job"]
    setup(check(setup_job(job)))
    monitor = watch.Watch(folder, psutil.Process())
    monitor.position = label
    original = worker.main

    def inspect(dest):
        monitor.start()
        try:
            original(dest)
        finally:
            monitor.finish()

    with patch.object(worker, "main", inspect):
        if label in SEPARATE:
            dest = folder / "replay"
            dest.mkdir(exist_ok=False)
            dump(dest / "job.json", dict(job=job))
            worker.main(dest)
        else:
            dest = attempt.ROOT / label
            attempt.one(label)
    u, v = [read(z / "worker.json") for z in (prev, dest)]
    assert u["field_sha"] == v["field_sha"] and u["snapshot"] == v["snapshot"]
    assert read(prev / "input.json") == read(dest / "input.json")
    for a, b in zip(u["batches"], v["batches"], strict=True):
        assert all(
            a.get(k) == b.get(k)
            for k in ("mesh", "rhs", "solution", "retained_r", "start", "count", "pol")
        )
    dump(
        folder / "identity.json",
        dict(
            label=label,
            source=sha(prev / "worker.json"),
            reproduced=sha(dest / "worker.json"),
            field=v["field_sha"],
            begin=v["begin"],
            end=v["end"],
            pid=v["pid"],
            main_thread=threading.main_thread().native_id,
            threads=job["threads"],
            backend=v["backend"],
        ),
    )


def observe(p, proc):
    rows = []
    while p.poll() is None:
        try:
            with proc.oneshot():
                t = time.perf_counter()
                cpu = proc.cpu_times()
                mem = proc.memory_info()
                io = proc.io_counters()
                ctxt = proc.num_ctx_switches()
                now = psutil.cpu_times()
                rows.append(
                    dict(
                        t=t,
                        cpu=cpu.user + cpu.system,
                        system=cpu.system,
                        rss=mem.rss,
                        commit=mem.private,
                        faults=mem.num_page_faults,
                        read=io.read_bytes,
                        write=io.write_bytes,
                        switches=ctxt.voluntary + ctxt.involuntary,
                        host=now.user + now.system,
                        threads=proc.num_threads(),
                        available=psutil.virtual_memory().available,
                    )
                )
        except (psutil.NoSuchProcess, psutil.ZombieProcess, psutil.AccessDenied):
            if p.poll() is not None:
                break
        try:
            p.wait(timeout=0.095)
        except subprocess.TimeoutExpired:
            pass
    return rows


def launch(label):
    preload()
    import native_watch

    folder = ROOT / label
    if (folder / "complete.json").exists():
        assert read(folder / "complete.json")["pid"] == read(folder / "identity.json")["pid"]
        return
    print("Diagnostic replay", label, flush=True)
    job = read(RAW / label / "done.json")["job"]
    folder.mkdir(exist_ok=False, parents=True)
    temp = folder / "tmp"
    temp.mkdir()
    env = environment(job["threads"], job["mode"], job["path"])
    env.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp))
    begin = time.perf_counter()
    with subprocess.Popen(
        [sys.executable, "-B", str(Path(__file__).resolve()), "--child", label],
        env=env,
        cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
    ) as p:
        # On Windows the venv executable can be a launcher with a separate solver child.
        while not (folder / "pid.json").exists():
            if p.poll() is not None:
                raise RuntimeError("Diagnostic ended before solver PID handshake")
            time.sleep(0.01)
        pid = read(folder / "pid.json")["pid"]
        proc = psutil.Process(pid)
        assert proc.pid == p.pid or proc.ppid() == p.pid
        helper = native_watch.start(pid, folder)
        rows = observe(p, proc)
        rc = p.wait()
        elapsed = time.perf_counter() - begin
        dump(folder / "samples.json", rows)
        native_watch.finish(helper, folder)
    assert rc == 0 and rows and (folder / "stages.jsonl").stat().st_size
    info = read(folder / "identity.json")
    assert info["pid"] == pid
    assert any(r["cpu"] > 0 and r["rss"] > 16 * 1024**2 for r in rows)
    dump(
        folder / "complete.json",
        dict(
            pid=pid,
            launcher_separate=pid != p.pid,
            start=begin,
            elapsed=elapsed,
            samples=len(rows),
            observers=HASHES,
        ),
    )
    print("Verified replay", label, round(elapsed, 2), len(rows), flush=True)


def run(pilot):
    import attempt

    launch(SEPARATE[0])
    if pilot:
        return
    launch(SEPARATE[1])
    for f in HIGH:
        tag = f"air{f}t4-"
        launch(tag + "s-auto")
        attempt.launch([tag + name for name in attempt.VARIANTS if name != "s-auto"])
        if any(
            b["miss"]
            for v in attempt.VARIANTS
            for b in read(attempt.ROOT / (tag + v) / "summary.json")["batches"]
        ):
            launch(tag + "lu")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--child")
    cli.add_argument("--pilot", action="store_true")
    args = cli.parse_args()
    if args.child:
        child(args.child)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run(args.pilot)
