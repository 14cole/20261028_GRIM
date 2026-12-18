"""Offline check of linked sweeps, including the aggregate complex-field hash."""

import hashlib
import struct
from collections import defaultdict
from functools import lru_cache

from tables import OUT, read_table
from verify import POLS, ROOT, close, read, unique


def frame(items):
    by_pol = defaultdict(list)
    for r in items:
        values = by_pol[r["pol"]]
        assert int(r["position"]) == len(values)
        values.append(struct.pack("<dd", float(r["real"]), float(r["imag"])))
    assert set(by_pol) == set(POLS)
    assert all(len(v) == 361 for v in by_pol.values())
    return b"".join(a + b for a, b in zip(by_pol["VV"], by_pol["HH"], strict=True))


@lru_cache(maxsize=24)
def reference_frames(lu):
    sources = defaultdict(list)
    for r in read_table("columns/" + lu):
        sources[r["run"]].append(r)
    return {k: frame(v) for k, v in sources.items()}


def verify_factors(step, fs, mode):
    assert len(fs) == 2 and [f["pol"] for f in fs] == list(POLS)
    for f in fs:
        assert f["backend"] == step["backend"] == "cpu_hmatrix"
        assert f["n"] == step["n"] and int(f["input_columns"]) == 361
        assert f["extended_cluster_limit"] == "1024"
        assert f["experiment"] == mode
        assert int(f["solve_blas_threads"]) > 0 and int(f["inverse_threads"]) > 0
    for name in (
        "solved_columns",
        "accepted_batches",
        "fallback_batches",
        "fallback_columns",
        "support_qr_attempts",
        "support_rows_skipped",
        "refinement_steps",
        "sheet_corrected_columns",
    ):
        assert sum(int(f[name] or 0) for f in fs) == int(step[name])
    for name, src in (("op_MiB", "retained_bytes"), ("inv_MiB", "inverse_bytes")):
        close(sum(int(f[src]) for f in fs) / 2**20, step[name])
    close(float(step["op_MiB"]) + float(step["inv_MiB"]), step["storage_MiB"])
    for name, src in (("max_rank", "max_rank"), ("inv_rank", "inverse_rank")):
        assert max(int(f[src]) for f in fs) == int(step[name])
    shared = all(int(f["shared_query_targets"]) == 2 for f in fs)
    assert step["shared"] == str(shared)
    for name, src in (("coefficients", "geometry_coefficients"), ("queries", "geometry_queries")):
        vals = [int(f[src]) for f in fs]
        if shared:
            assert vals[0] == vals[1]
            assert int(step[name]) == vals[0]
        else:
            assert int(step[name]) == sum(vals)


def prove(name, stats, diffs):
    root = OUT / "series" / name
    master = read(ROOT / "sequences" / (name + ".json"))
    runs = unique("runs", "run", root)
    outer = unique("runs", "run", OUT / "series" / "whole") if name in ("follow", "recheck") else runs
    steps = unique("steps", "label", root)
    factors = unique("factors", "run pol", root)
    assert len(steps) == sum(len(v["steps"]) for v in master)
    assert len(steps) * 2 == len(factors)
    prev = None
    for job in master:
        run = runs[job["label"],]
        assert all(
            str(job[x]) == run[x]
            for x in ("key", "case", "variant", "profile", "width", "threads", "degree", "order")
        )
        if prev:
            assert prev <= run["start"]
        prev = run["end"]
        sha = hashlib.sha256()
        batch = []
        for spec in job["steps"]:
            step = steps[spec["label"],]
            assert step["run"] == job["label"] and step["variant"] == spec["variant"] == job["variant"]
            assert int(step["frequency"]) == spec["freq"] and spec["threads"] == job["threads"]
            assert step["source"] == spec["key"] + "-" + spec["variant"]
            src = step["source"]
            if step["same_field"] == "True":
                payload = reference_frames(stats[src, "VV"]["lu"])[src]
            else:
                payload = frame(diffs[spec["label"]])
            assert hashlib.sha256(payload).hexdigest() == step["field"]
            sha.update(payload)
            verify_factors(step, [factors[step["step"], p] for p in POLS], spec["mode"])
            batch.append(step)
        assert run["field"] == sha.hexdigest()
        assert run["backend"] == ",".join(s["backend"] for s in batch)
        assert int(run["matched_steps"]) == sum(t["same_field"] == "True" for t in batch)
        assert run["same_routing"] == str(all(t["same_routing"] == "True" for t in batch))
        if job["profile"] == "plain":
            assert float(run["observer_s"]) == 0 and run["capture"] == job["capture"]
            assert run["same_field"] == str(outer[job["capture"],]["field"] == run["field"])
        for m in ("op_MiB", "inv_MiB", "storage_MiB", "max_rank", "inv_rank"):
            close(max(float(s[m]) for s in batch), run[m])
    print(
        name, len(master), "whole-process hashes,", len(factors), "per-polarization structures verified"
    )
