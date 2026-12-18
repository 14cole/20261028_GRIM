"""Recheck the 6 GHz low-CPU interval after the same 1–5 GHz calls.

This diagnostic has Python stack, scheduler-state and memory observers.
It is excluded from timing. All original whole-sweep records stay read-only.
"""

import argparse
import csv
import importlib.util
import msvcrt
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil

from config import RAW, check, dump, environment, norm_sha, read, setup, setup_job, sha
from latency import HASHES, observe, preload
from latency_report import scheduler, stage_info
from sequence import DEST
from tables import OUT, write

HOME = RAW / "sweep-watch"
TARGET = OUT / "series" / "latency"
ARMS = ("whole-fitQR-3A", "whole-fitQR-4A")


def prefix(label):
    j = read(RAW / label / "done.json")["job"]
    assert j["variant"] == "s-qr" and j["profile"] == "plain" and j["threads"] == 4
    assert j["frequencies"] == list(range(1, 11))
    return dict(j, frequencies=j["frequencies"][:6], steps=j["steps"][:6])


def child(label):
    f = HOME / label
    proc = psutil.Process()
    dump(f / "pid.tmp", dict(pid=proc.pid))
    (f / "pid.tmp").rename(f / "pid.json")
    j = prefix(label)
    folder = f / "process"
    folder.mkdir()
    dump(folder / "job.json", dict(job=j))
    filename = DEST / "scripts" / "worker.py"
    assert read(DEST / "frozen.json")["worker.py"] == norm_sha(filename)
    spec = importlib.util.spec_from_file_location("frequency_sequence", filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    setup(check(setup_job(j)))
    preload()
    import watch

    monitor = watch.Watch(f, proc)
    monitor.position = label
    monitor.start()
    try:
        module.series(folder)
    finally:
        monitor.finish()
    interval = read(folder / "intervals.json")
    assert len(interval) == 6
    signs = []
    for step in j["steps"]:
        original = RAW / step["label"]
        trial = f / step["label"]
        u, v = [read(p / "worker.json") for p in (original, trial)]
        assert v["pid"] == proc.pid and u["job"] == v["job"] == step
        assert u["field_sha"] == v["field_sha"] and not v["batches"]
        for key in ("input.json", "options.json"):
            assert read(original / key) == read(trial / key)
        meta = read(trial / "meta.json")
        assert meta["quality_gate"]["passed"] and meta["condition_est_computed"]
        signs.append(
            dict(
                label=step["label"],
                field=v["field_sha"],
                original=sha(original / "worker.json"),
                replay=sha(trial / "worker.json"),
                backend=v["backend"],
                solver_s=v["solver_s"],
            )
        )
    dump(
        f / "identity.json",
        dict(
            pid=proc.pid,
            begin=interval[0]["start"],
            main_thread=threading.main_thread().native_id,
            signatures=signs,
            observers=HASHES,
            driver=norm_sha(filename),
        ),
    )


def launch(label):
    f = HOME / label
    if (f / "done.json").exists():
        return
    j = prefix(label)
    tree = setup_job(j)
    check(tree)
    f.mkdir(exist_ok=False, parents=True)
    temp = f / "tmp"
    temp.mkdir()
    env = environment(j["threads"], j["mode"], j["path"])
    env.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp))
    preload()
    import native_watch

    print("Prefix observer", label, flush=True)
    with subprocess.Popen(
        [sys.executable, "-B", str(Path(__file__).resolve()), "--child", label],
        env=env,
        cwd=tree / "tools" / "GHOST" / "ghost_backend",
    ) as launcher:
        while not (f / "pid.json").exists():
            if launcher.poll() is not None:
                raise RuntimeError("Solver PID was unavailable")
            time.sleep(0.01)
        pid = read(f / "pid.json")["pid"]
        proc = psutil.Process(pid)
        assert pid == launcher.pid or proc.ppid() == launcher.pid
        observer = native_watch.start(pid, f)
        samples = observe(launcher, proc)
        code = launcher.wait()
        dump(f / "samples.json", samples)
        native_watch.finish(observer, f)
    assert code == 0 and len(samples) > 0
    assert pid == read(f / "identity.json")["pid"] == read(f / "process" / "exit.json")["pid"]
    check(tree)
    dump(
        f / "done.json",
        dict(
            separate=pid != launcher.pid,
            exit=code,
            pid=pid,
            samples=len(samples),
            source=norm_sha(__file__),
        ),
    )


def report():
    allrows = {k: [] for k in ("frames", "stages", "threads", "counters", "calls", "runs")}
    for label in ARMS:
        f = HOME / label
        done = read(f / "done.json")
        info = read(f / "identity.json")
        assert done["exit"] == 0 and done["source"] == norm_sha(__file__)
        assert info["observers"] == HASHES
        assert read(f / "process" / "exit.json")["pid"] == info["pid"] == done["pid"]
        stage, frames = stage_info(f, info)
        native = scheduler(f, info)
        calls = read(f / "process" / "intervals.json")
        old = RAW / label
        original = read(old / "done.json")
        allrows["runs"].append(
            dict(
                run=label,
                worker=done["source"],
                driver=info["driver"],
                proxy=done["separate"],
                samples=done["samples"],
                stacks=len(stage),
                states=len(native),
                monitor=sha(f / "samples.json"),
            )
        )
        for sig, entry, prior in zip(
            info["signatures"], calls, read(old / "intervals.json")[:6], strict=True
        ):
            assert sig["original"] == sha(RAW / sig["label"] / "worker.json") and sig["replay"] == sha(
                f / sig["label"] / "worker.json"
            )
            allrows["calls"].append(
                dict(
                    run=label,
                    **sig,
                    frequency=entry["freq"],
                    original_start=prior["start"] - original["start_timer"],
                    original_end=prior["end"] - original["start_timer"],
                    replay_start=entry["start"] - info["begin"],
                    replay_end=entry["end"] - info["begin"],
                )
            )
        for k, records in [("stages", stage), ("frames", frames), ("threads", native)]:
            allrows[k].extend(dict(run=label, **r) for r in records)
        counters = allrows["counters"]
        with (old / "samples.csv").open(newline="", encoding="utf8") as fp:
            for k, r in enumerate(csv.DictReader(fp)):
                if float(r["offset_s"]) > prior["end"] - original["start_timer"] + 0.3:
                    break
                counters.append(dict(run=label, source="original", index=k, **r))
        for k, v in enumerate(read(f / "samples.json")):
            counters.append(
                dict(
                    run=label,
                    source="replay",
                    index=k,
                    offset_s=v["t"] - info["begin"],
                    cpu_s=v["cpu"],
                    sys_s=v["system"],
                    rss=v["rss"],
                    private=v["commit"],
                    available=v["available"],
                    switches=v["switches"],
                    threads=v["threads"],
                    host_busy_s=v["host"],
                    read_bytes=v["read"],
                    write_bytes=v["write"],
                    faults=v["faults"],
                )
            )
    for key, items in allrows.items():
        write(key, items, TARGET, zipped=key not in ("runs", "calls"))
    from verify_sweep_watch import calculate

    calculate(True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    cli = argparse.ArgumentParser()
    cli.add_argument("--child", choices=ARMS)
    cli.add_argument("--export", action="store_true")
    options = cli.parse_args()
    if options.child:
        child(options.child)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            if not options.export:
                for arm in ARMS:
                    launch(arm)
            report()
