"""Attribute operator storage to actual assembly choices, without changing any decision.

Record the output of each pilot and main wave of far-list calculations in the
existing consumer thread. Only the diagnostic processes install this observer.
"""

import argparse
import hashlib
import msvcrt
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, norm_sha, read, setup, setup_job, sha
from tables import OUT, write

LOC = RAW / "interactions"
NAMES = [f"air{k}t4-{v}-qr" for k in (6, 5, 7, 1, 2, 3, 4, 8, 9, 10) for v in ("s", "w")]
NAMES += [f"switch{t}-{v}-qr" for t in [4, 1] for v in ("s", "t", "w")]


def instrument(hm):
    original = hm._run
    events = []

    def run(tasks, consume, checkpoint):
        parent = sys._getframe(1)
        frame = parent.f_locals
        if (
            parent.f_code.co_name != "_assemble"
            or parent.f_globals is not vars(hm)
            or "pilot" not in frame
        ):
            del parent, frame
            return original(tasks, consume, checkpoint)
        pilot = set(frame["pilot"])
        level = int(frame["level"])
        initial = int(frame["previous"])
        main = frame.get("guess")
        density = float(frame["first"].density)
        joint = len(frame["targets"])
        del parent, frame

        def inspect(index, item):
            rows, largest, queries = item
            k = int(rows[0].row)
            sample = k in pilot
            guess = initial if sample else int(main)
            assert len(rows) == joint == 2
            for pol, r in zip(("VV", "HH"), rows):
                assert r.row == k
                m = int(r.stop - r.start)
                w = int(len(r.columns))
                bypass = bool(largest is None)
                dense = r.v is None
                size = int(r.nbytes)
                rank = 0 if dense else int(r.u.shape[1])
                passed = (
                    m * w <= hm.DENSE_LIST_ENTRIES and guess * (m + w) >= hm.DENSE_LIST_FRACTION * m * w
                )
                assert bypass == passed
                assert size == 16 * (m * w if dense else rank * (m + w)) + 8 * (w + len(r.ranges) + 1)
                route = "cross"
                if bypass:
                    if not dense:
                        route = "direct_svd"
                    elif m * w > hm.DIRECT_SVD_ENTRIES or min(m, w) > hm.DIRECT_SVD_WIDTH:
                        route = "direct_cap"
                    else:
                        route = "direct_exact"
                elif dense:
                    route = "cross_exact"
                events.append(
                    dict(
                        pol=pol,
                        level=level,
                        cluster=k,
                        pilot=sample,
                        wave_index=index,
                        density=density,
                        guess=guess,
                        start=int(r.start),
                        stop=int(r.stop),
                        height=m,
                        width=w,
                        ranges=len(r.ranges),
                        columns_sha256=hashlib.sha256(
                            r.columns.astype("<i8", copy=False).tobytes()
                        ).hexdigest(),
                        calibration_rank=None if bypass else int(largest),
                        route=route,
                        dense=dense,
                        rank=rank,
                        storage=size,
                        queries=int(queries[0]),
                        coefficients=int(queries[1]),
                    )
                )
            return consume(index, item)

        return original(tasks, inspect, checkpoint)

    return run, events


def one(name):
    import numpy as np
    import psutil

    import worker

    parent = RAW / name
    a = read(parent / "worker.json")
    j = a["job"]
    assert j["profile"] == "capture" and j["path"] == "qr"
    assert j["label"] == name
    base = check(setup_job(j))
    setup(base)
    from ghost_backend.compressed import hmatrix as hm

    run, events = instrument(hm)
    dest = LOC / name
    dest.mkdir(parents=True, exist_ok=False)
    dump(dest / "job.json", dict(job=j))
    started = time.perf_counter()
    cpu = time.process_time()
    with patch.object(hm, "_run", run):
        worker.main(dest)
    elapsed = time.perf_counter() - started
    used = time.process_time() - cpu
    b = read(dest / "worker.json")
    assert read(dest / "input.json") == read(parent / "input.json")
    assert b["field_sha"] == a["field_sha"] and b["snapshot"] == a["snapshot"]
    assert len(a["batches"]) == len(b["batches"]) == 4
    assert events and len(events) % 2 == 0, "No observed far-list wave"
    for old, new in zip(a["batches"], b["batches"]):
        assert all(old[k] == new[k] for k in ("mesh", "rhs", "solution", "pol", "start", "count"))
        if old["retained_r"] != new["retained_r"]:
            file = str(old["index"]) + "-r.npy"
            x, y = (np.load(p / file, allow_pickle=False) for p in (dest, parent))
            assert np.array_equal(x, y)
    fresh = read(dest / "meta.json")["experimental_cpu"]["systems"]
    orig = read(parent / "meta.json")["experimental_cpu"]["systems"]
    metadata = []
    for pol, item, before in zip(("VV", "HH"), fresh, orig, strict=True):
        actual = item["compressed"]
        keys = "retained_bytes near_bytes far_bytes near_coefficients near_rows max_rank interaction_lists dense_interaction_lists direct_svd_lists geometry_coefficients geometry_queries shared_query_targets".split()
        assert all(actual[k] == before["compressed"][k] for k in keys)
        assert actual["shared_query_targets"] == 2
        assert (
            sum(v["pol"] == pol for v in events)
            == actual["interaction_lists"] + actual["dense_interaction_lists"]
        )
        metadata.append(dict(pol=pol, **{k: actual[k] for k in keys}))
    limits = {
        k: getattr(hm, k)
        for k in (
            "PILOT_LISTS",
            "DENSE_LIST_ENTRIES",
            "DENSE_LIST_FRACTION",
            "DIRECT_SVD_ENTRIES",
            "DIRECT_SVD_WIDTH",
            "EXTENDED_CLUSTER_LIMIT",
        )
    }
    mem = psutil.Process().memory_info()
    dump(
        dest / "summary.json",
        dict(
            events=events,
            metadata=metadata,
            limits=limits,
            run=name,
            input=b["snapshot"],
            elapsed=elapsed,
            cpu=used,
            rss=mem.peak_wset,
            commit=mem.peak_pagefile,
            field=b["field_sha"],
            solutions=[t["solution"] for t in b["batches"]],
            worker=sha(dest / "worker.json"),
            driver=norm_sha(__file__),
        ),
    )
    print(name, len(events), "polarization-specific lists verified against original output", flush=True)


def launch(names):
    for name in names:
        assert name in NAMES
        base = RAW / name
        record = LOC / name / "summary.json"
        if record.exists():
            loaded = read(record)
            assert loaded["driver"] == norm_sha(__file__) and loaded["worker"] == sha(
                record.parent / "worker.json"
            )
            continue
        j = read(base / "done.json")["job"]
        env = environment(j["threads"], j["mode"], j["path"])
        folder = LOC / "scratch"
        folder.mkdir(exist_ok=True, parents=True)
        env.update(TEMP=str(folder), TMP=str(folder), TMPDIR=str(folder))
        subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--one", name],
            env=env,
            cwd=setup_job(j) / "tools" / "GHOST" / "ghost_backend",
            check=True,
        )


def export():
    signals, meta, labels = [], [], []
    limits = None
    for name in NAMES:
        p = LOC / name / "summary.json"
        info = read(p)
        assert info["run"] == name and info["driver"] == norm_sha(__file__)
        assert info["worker"] == sha(p.parent / "worker.json")
        actual = info.pop("limits")
        limits = limits or actual
        assert limits == actual
        for v in info.pop("events"):
            signals.append(dict(run=name, **v))
        for v in info.pop("metadata"):
            meta.append(dict(run=name, **v))
        labels.append(info)
    output = OUT / "interaction_lists"
    output.mkdir(exist_ok=True, parents=True)
    dump(output / "limits.json", limits)
    write("waves", signals, output, zipped=True)
    write("operators", meta, output)
    write("replay", labels, output)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--one", choices=NAMES)
    p.add_argument("--runs", nargs="+", choices=NAMES)
    p.add_argument("--export", action="store_true")
    args = p.parse_args()
    if args.one:
        one(args.one)
    else:
        if not args.export:
            with (RAW / "campaign.lock").open("a+b") as lock:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                launch(args.runs or NAMES)
        if not args.runs:
            export()
