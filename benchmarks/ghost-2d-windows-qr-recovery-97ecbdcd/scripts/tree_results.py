"""Summarize original native memory observations and the separate process-tree replays."""

from collections import Counter, defaultdict
from statistics import median
from hashlib import sha256
import json
import numpy as np

from config import RAW, ROOT, read, sha, FIELD
from tables import write, read_table, OUT
from tree_watch import selection
from columns import fields
from scopes import markdown

M = 2**20


def memory(meta):
    m = meta["memory_accounting"]
    rt = meta["runtime_profile"]
    all_workers = m.get("worker_samples", [])
    row = dict(
        native_tree_rss_MiB=rt.get("sampled_peak_process_tree_rss_bytes", 0) / M,
        native_tree_private_MiB=rt.get("sampled_peak_process_tree_private_bytes", 0)
        / M,
        incomplete=rt.get("process_tree_incomplete_samples"),
        worker_samples=len(all_workers),
        processes=max((v["processes"] for v in all_workers), default=0),
        complete_samples=sum(bool(v["complete"]) for v in all_workers),
        worker_rss_MiB=max((v["rss_bytes"] for v in all_workers), default=0) / M,
        worker_private_MiB=max((v["private_bytes"] for v in all_workers), default=0)
        / M,
        worker_reservation_MiB=max(
            (v["reservation_bytes"] for v in all_workers), default=0
        )
        / M,
    )
    return row


def native():
    output = []
    original = {r["process"]: r for r in read_table("timing/activity")}
    for r in read_table("runs"):
        if r["profile"] != "plain":
            continue
        v = memory(read(RAW / r["run"] / "meta.json"))
        a = original[r["process"]]
        output.append(
            dict(
                run=r["run"],
                key=r["key"],
                threads=r["threads"],
                mode=r["mode"],
                arm=r["arm"],
                backend=r["backend"],
                repeat=r["repeat"],
                solver_s=r["solver_s"],
                peak_MiB=r["peak_MiB"],
                peak_commit_MiB=r["peak_commit_MiB"],
                process_flat_s=a["flat_s"],
                process_low_s=a["longest_low"],
                **v,
            )
        )
    write("timing/tree_native", output)
    print(
        "original samples",
        Counter(
            (x["backend"], x["processes"], float(x["process_flat_s"]) >= 0.5)
            for x in output
        ),
    )
    return {r["run"]: r for r in output}


def flat(seq, metric):
    i = j = start = 0
    for k, s in enumerate(seq):
        if s[metric] != seq[start][metric]:
            start = k
        if s["t"] - seq[start]["t"] > seq[j]["t"] - seq[i]["t"]:
            i, j = start, k
    return i, j, seq[j]["t"] - seq[i]["t"]


def report(kind, job, observed, logs, samples, stacks):
    name = job["label"]
    folder = RAW / "tree" / kind / name
    checks = read(folder / "done.json")
    key = checks["signature"]
    assert key["job"] == job and key["kind"] == kind
    assert key["controller"] == sha(ROOT / "scripts/tree_watch.py")
    script = "stack_worker" if kind == "stacks" else "worker"
    assert key["script"] == sha(ROOT / "scripts" / (script + ".py"))
    for k in ("samples", "tree"):
        assert checks[k] == sha(folder / (k + ".json"))
    x = read(folder / "tree.json")
    seq = read(folder / "samples.json")
    worker = read(folder / "worker.json")
    meta = read(folder / "meta.json")
    orig = read(RAW / name / "done.json")
    assert (
        worker["gate"]
        and worker["backend"] == orig["backend"] == "cpu_compressed"
        and not x["code"]
    )
    assert read(folder / "input.json") == read(RAW / name / "input.json")
    assert read(folder / "options.json") == read(RAW / name / "options.json")
    a = np.load(folder / "fields.npy", allow_pickle=False)
    assert sha256(a.tobytes()).hexdigest() == checks["worker"] == worker["field_sha"]
    same = np.array_equal(a, fields(name))
    assert same == checks["same_field"]
    ref = fields(job["ref"])
    error = abs(a - ref) / np.max(abs(ref), axis=0)
    assert np.isfinite(error).all()
    i, j, w = flat(seq, "parent")
    _, _, flat_all = flat(seq, "cpu")
    record = x["records"]
    for z in record:
        logs.append(dict(kind=kind, job=name, **z))
    assert [z["slot"] for z in record] == list(range(len(record)))
    cpu = sum(v["system_s"] + v["user_s"] for v in record)
    parent = record[0]["user_s"] + record[0]["system_s"]
    assert cpu >= seq[-1]["cpu"] - 1e-6 and parent >= seq[-1]["parent"] - 1e-6
    peak = max(s.get("rss", 0) for s in seq)
    work = memory(meta)
    for k, v in enumerate(seq):
        samples.append(dict(kind=kind, job=name, sample=k, **v))
    delta = seq[j]["child_cpu"] - seq[i]["child_cpu"]
    result = dict(
        kind=kind,
        job=name,
        key=job["key"],
        threads=job["threads"],
        arm=job["arm"],
        repeat=job["repeat"],
        sequence=job["sequence"],
        start=x["start"],
        wall_s=x["wall_s"],
        solver_s=worker["solver_s"],
        parent_cpu_s=parent,
        descendant_cpu_s=cpu - parent,
        tree_cpu_s=cpu,
        average_cores=cpu / x["wall_s"],
        peak_process_MiB=record[0]["rss_peak"] / M,
        peak_process_commit_MiB=record[0]["commit_peak"] / M,
        sampled_tree_rss_MiB=peak / M,
        sampled_tree_private_MiB=max(z.get("private", 0) for z in seq) / M,
        sampled_tree_commit_MiB=max(z.get("commit", 0) for z in seq) / M,
        sampled_scratch_MiB=max(z["scratch"] for z in seq) / M,
        sampled_peak_processes=max(len(z["active"]) for z in seq),
        retained_handles=len(record),
        missed_handle_attempts=sum(x["missed_opens"].values()),
        sample_count=len(seq),
        sample_gap_max_s=max(v["t"] - u["t"] for u, v in zip(seq, seq[1:])),
        parent_flat_s=w,
        tree_flat_s=flat_all,
        flat_begin=seq[i]["t"],
        flat_end=seq[j]["t"],
        cpu_during_flat_s=delta,
        cores_during_flat=delta / w if w > 0 else None,
        field_equal=same,
        field_max=float(error.max()),
        field_misses=int((error > FIELD).sum()),
        original_solver_s=observed[name]["solver_s"],
        original_parent_flat_s=observed[name]["process_flat_s"],
        original_native_tree_MiB=observed[name]["native_tree_rss_MiB"],
        **work,
    )
    if kind == "stacks":
        assert checks["traces"] == sha(folder / "stacks.jsonl")
        frames = [
            json.loads(line)
            for line in (folder / "stacks.jsonl").read_text().splitlines()
        ]
        hits = []
        for z in frames:
            t = z["clock"] - x["zero"]
            main = next(s["calls"] for s in z["stacks"] if s["name"] == "MainThread")
            tile = any(
                f[0] == "tile_processes.py" and f[1] == "compressed_tiles" for f in main
            )
            wait = any(f[1] == "wait" for f in main) and any(
                f[1] == "result" for f in main
            )
            if tile and wait:
                hits.append(t)
            stacks.append(
                dict(
                    job=name,
                    offset=t,
                    cpu=z["cpu"],
                    tile=tile,
                    wait=wait,
                    in_flat=seq[i]["t"] <= t <= seq[j]["t"],
                    frames=z["stacks"],
                )
            )
        result.update(
            stack_samples=len(frames),
            tile_future_wait_samples=len(hits),
            flat_wait_samples=sum(seq[i]["t"] <= t <= seq[j]["t"] for t in hits),
        )
        if hits:
            left = min(range(len(seq)), key=lambda k: abs(seq[k]["t"] - hits[0]))
            r = min(range(len(seq)), key=lambda k: abs(seq[k]["t"] - hits[-1]))
            result.update(
                first_wait_s=hits[0],
                last_wait_s=hits[-1],
                worker_cpu_between_waits_s=seq[r]["child_cpu"] - seq[left]["child_cpu"],
            )
    return result


def publish(obs, data, frames):
    clean = [r for r in data if r["kind"] == "time"]
    traced = [r for r in data if r["kind"] == "stacks"]
    out = []
    groups = defaultdict(list)
    pair = defaultdict(dict)
    for row in clean:
        groups[row["key"], row["arm"]].append(row)
        pair[row["key"], row["repeat"]][row["arm"]] = row
    measures = "solver_s wall_s parent_cpu_s descendant_cpu_s tree_cpu_s peak_process_MiB sampled_tree_rss_MiB sampled_tree_private_MiB sampled_tree_commit_MiB parent_flat_s tree_flat_s cores_during_flat native_tree_rss_MiB original_native_tree_MiB original_solver_s".split()
    for (k, arm), a in sorted(groups.items()):
        assert len(a) == len({v["repeat"] for v in a}) == 6
        z = dict(key=k, arm=arm, n=len(a))
        for m in measures:
            y = [float(x[m]) for x in a if x.get(m) is not None]
            if y:
                z[m] = median(y)
                z[m + "_min"] = min(y)
                z[m + "_max"] = max(y)
        out.append(z)
    differences = []
    for (k, i), group in sorted(pair.items()):
        assert set(group) == set("BQR")
        seq = "".join(
            x["arm"] for x in sorted(group.values(), key=lambda r: r["start"])
        )
        assert all(v["sequence"] == seq for v in group.values())
        for arm in "BQ":
            x, y = group[arm], group["R"]
            rec = dict(key=k, repeat=i, control=arm, candidate="R", sequence=seq)
            for m in measures:
                if x.get(m) and y.get(m):
                    rec[m + "_pct"] = 100 * (float(y[m]) / float(x[m]) - 1)
                    rec[m + "_difference"] = float(y[m]) - float(x[m])
            differences.append(rec)
    write("timing/tree_medians", out)
    write("timing/tree_pairs", differences)
    flat = [v for v in obs.values() if float(v["process_flat_s"]) >= 0.5]
    waits = [x for x in traced if x["processes"]]
    print(
        "tree",
        len(clean),
        "stack tests",
        len(traced),
        "positive wait",
        len(waits),
        "frames",
        len(frames),
    )
    print(
        "peak tree flat",
        max(v["tree_flat_s"] for v in clean),
        "parent",
        min(v["parent_flat_s"] for v in clean),
        max(v["parent_flat_s"] for v in clean),
    )
    print("open attempts missed", sum(v["missed_handle_attempts"] for v in data))
    print(
        "match and misses", Counter((v["field_equal"], v["field_misses"]) for v in data)
    )
    print("incomplete native", sum(v["incomplete"] or 0 for v in obs.values()))

    def fmt(v):
        return f"{v:.2f}"

    text = [
        "# Worker processes and tiled assembly",
        "",
        f"Among the original clean calls, {len(flat)} had a solver-process CPU counter flat for at least half a second. Of these, {sum(bool(v['processes']) for v in flat)} used separately accounted worker processes. See [native memory](tree_native.csv). The main cost tables always use the solver-process CPU, working set and commitment. They exclude descendant counters. Process wall time covers the full wait.",
        "",
        "## Separate repeated measurements",
        "",
        "Each row is the median of six additional four-thread runs. Times are seconds. Memory values are MiB. The first solver time is the original measurement. The next is from the follow-up with a separate process-tree observer. CPU is the sum of final kernel and user times from retained Windows handles. The RSS and private sums use concurrent live samples. They are separate maxima, not sums of individual peaks. Shared pages can count more than once in RSS. Short-lived activity between samples can go unseen.",
        "",
        markdown(
            [
                "Input",
                "Arm",
                "Original solver",
                "Replay solver",
                "Parent CPU",
                "Children CPU",
                "Tree CPU",
                "Tree RSS",
                "Tree private",
                "Flat parent",
                "Flat tree",
            ],
            [
                [
                    v["key"],
                    v["arm"],
                    *[
                        fmt(v[k])
                        for k in "original_solver_s solver_s parent_cpu_s descendant_cpu_s tree_cpu_s sampled_tree_rss_MiB sampled_tree_private_MiB parent_flat_s tree_flat_s".split()
                    ],
                ]
                for v in out
            ],
        ),
        "## Matching contrasts",
        "",
        "The medians below use paired changes within the follow-up runs. Tree CPU includes child activity outside any flat interval. Δ is R minus the named control. Native and follow-up times are not pooled.",
        "",
        markdown(
            ["Input", "Control", "Solver Δ %", "CPU Δ %", "RSS Δ MiB", "Private Δ MiB"],
            [
                [
                    k,
                    arm,
                    *[
                        fmt(
                            median(
                                r[m]
                                for r in differences
                                if r["key"] == k and r["control"] == arm
                            )
                        )
                        for m in "solver_s_pct tree_cpu_s_pct sampled_tree_rss_MiB_difference sampled_tree_private_MiB_difference".split()
                    ],
                ]
                for k, arm in sorted(groups)
                if arm in "BQ"
            ],
        ),
        "## Stack probes",
        "",
        "These dedicated diagnostic runs add a Python observer thread. Wait samples contain a main-thread call to the tile process implementation, a future result and a wait. The CPU column counts descendants between the first and last observed waits, including any intervening work. These times are excluded from performance comparisons.",
        "",
        markdown(
            [
                "Input",
                "T",
                "Arm",
                "Worker count",
                "Wait samples",
                "All samples",
                "CPU between waits",
            ],
            [
                [
                    v["key"],
                    v["threads"],
                    v["arm"],
                    v["processes"],
                    v["tile_future_wait_samples"],
                    v["stack_samples"],
                    fmt(v["worker_cpu_between_waits_s"])
                    if v.get("worker_cpu_between_waits_s")
                    else "—",
                ]
                for v in traced
            ],
        ),
        "See [replays](tree_runs.csv), [medians](tree_medians.csv), [paired changes](tree_pairs.csv), [individual processes](tree_handles.csv), [sampled counters](tree_samples.csv.gz) and [Python stack locations](tree_stacks.csv.gz). Slot 0 is the actual solver. Later slots denote its observed descendants. The active array gives slot, cumulative CPU, working set bytes, private bytes and OS threads. Original samples of the tree are taken about once per second. Follow-up samples use a nominal 50 ms interval plus observer overhead. Each series retains its own counters and original labels.",
        "",
    ]
    (OUT / "timing/WORKERS.md").write_text(
        "\n".join(text), encoding="utf8", newline="\n"
    )


def main():
    original = native()
    data, logs, samples, frames = [], [], [], []
    for kind in ("stacks", "time"):
        for job in selection(kind):
            data.append(report(kind, job, original, logs, samples, frames))
    write("timing/tree_runs", data)
    write("timing/tree_handles", logs)
    write("timing/tree_samples", samples, zipped=True)
    write("timing/tree_stacks", frames, zipped=True)
    publish(original, data, frames)


if __name__ == "__main__":
    main()
