"""Match passive Windows thread and Python stage observations to long CPU plateaus."""

import argparse
import csv
import json
import statistics as st
from bisect import bisect_left
from collections import Counter

from config import RAW, read, sha
from events import intervals
from latency import HASHES, HIGH, ROOT, SEPARATE
from tables import write


def nearest(a, t, field="time_s"):
    # Lists are time ordered. Pick the earlier in a tie.
    i = bisect_left(a, t, key=lambda v: v[field])
    return min(a[max(0, i - 1) : i + 1], key=lambda r: abs(r[field] - t))


def stage_info(path, ident):
    frames = {}
    stages = []
    for raw in (path / "stages.jsonl").read_text(encoding="utf8").splitlines():
        v = json.loads(raw)
        t = v["t"] - ident["begin"]
        ids = []
        main = None
        names = []
        for rec in v["stacks"]:
            # No absolute path, local variables, thread ID or arguments are exported.
            trace = " > ".join(f"{a}/{b}/{n}" for a, b, n in rec["frames"])
            assert "\\" not in trace
            number = frames.setdefault(trace, len(frames))
            ids.append(number)
            if rec["tid"] == ident["main_thread"]:
                main = number
                names = [b for a, b, n in rec["frames"]]
        extra = {}
        if "native" in v:

            def cpu(which):
                match = [x + y for tid, x, y in v[which] if tid == ident["main_thread"]]
                return match[0] if match else None

            now, previous = cpu("native"), cpu("previous_native")
            extra.update(
                main_cpu_since_reset=now - previous
                if now is not None and previous is not None
                else None,
                watch_rss=v["memory"]["rss"],
                watch_private=v["memory"]["private"],
                watch_faults=v["memory"]["num_page_faults"],
                watch_read_bytes=v["io"]["read_bytes"],
                watch_write_bytes=v["io"]["write_bytes"],
                watch_read_count=v["io"]["read_count"],
                watch_write_count=v["io"]["write_count"],
            )
        stages.append(
            dict(
                **extra,
                time_s=t,
                cpu_s=v["cpu"],
                stages=v["stages"],
                phase=v["phase"],
                main=main,
                coordinator=names[:8],
                stack_ids=ids,
                low_s=v["low_cpu_s"],
            )
        )
    assert stages and all(a["time_s"] <= b["time_s"] for a, b in zip(stages, stages[1:]))
    return stages, [dict(stack=i, frames=s) for s, i in frames.items()]


def scheduler(path, ident):
    out = []
    for line in (path / "native-states.txt").read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        start, stop, freq, *values = line.split()
        lag = (int(stop) - int(start)) / int(freq)
        t = int(start) / int(freq) + lag / 2 - ident["begin"]
        states = Counter()
        main = ""
        for value in values:
            tid, state, wait = value.split(",")
            key = state + ("/" + wait if wait != "-" else "")
            states[key] += 1
            if int(tid) == ident["main_thread"]:
                main = key
        out.append(dict(time_s=t, sample_s=lag, states=dict(states), main=main, threads=len(values)))
    assert out and any(abs(r["time_s"]) < 1 for r in out)
    assert any(v["main"] for v in out)
    return out


def ranges(signals, offset, run, source, stages, native):
    for kind, i, j in intervals(signals):
        a, b = signals[i], signals[j]
        first = a["offset_s"] - offset
        last = b["offset_s"] - offset
        center = (first + last) / 2
        middle = nearest(stages, center)
        cpu_middle = nearest(stages, (a["cpu_s"] + b["cpu_s"]) / 2, "cpu_s")
        state = nearest(native, center)
        stack = [v for v in stages if first <= v["time_s"] <= last]
        sched = [v for v in native if first <= v["time_s"] <= last]

        def diff(k):
            return float(b[k]) - float(a[k])

        gap = max(signals[z + 1]["offset_s"] - signals[z]["offset_s"] for z in range(i, j))

        def largest_gap(rows):
            ts = [first, *[v["time_s"] for v in rows], last]
            return max(v - u for u, v in zip(ts, ts[1:]))

        after = signals[j + 1] if j + 1 < len(signals) else None
        yield dict(
            run=run,
            following_s=after["offset_s"] - b["offset_s"] if after else None,
            following_write_bytes=int(after["write_bytes"] - b["write_bytes"]) if after else None,
            following_read_bytes=int(after["read_bytes"] - b["read_bytes"]) if after else None,
            python_gap_s=largest_gap(stack),
            state_gap_s=largest_gap(sched),
            source=source,
            kind=kind,
            start_s=first,
            end_s=last,
            duration_s=last - first,
            cpu_s=diff("cpu_s"),
            read_bytes=int(diff("read_bytes")),
            write_bytes=int(diff("write_bytes")),
            faults=int(diff("faults")),
            rss_bytes=int(diff("rss")),
            private_bytes=int(diff("private")),
            host_busy_s=diff("host_busy_s"),
            samples=j - i + 1,
            worst_gap_s=gap,
            snapshots=len(stack),
            stage_counts=dict(Counter("/".join(v["stages"]) for v in stack)),
            main_frames=dict(Counter(v["main"] for v in stack if v["main"] is not None)),
            frame=middle["main"],
            stack_offset_s=middle["time_s"] - center,
            cpu_frame=cpu_middle["main"],
            cpu_offset_s=cpu_middle["cpu_s"] - (a["cpu_s"] + b["cpu_s"]) / 2,
            thread_samples=len(sched),
            main_states=dict(Counter(v["main"] for v in sched)),
            nearest_main=state["main"],
            state_offset_s=state["time_s"] - center,
        )


def identity(path, rep, accepted):
    info = read(path / "identity.json")
    exit_data = read(rep / "exit.json")
    samples = read(path / "samples.json")
    solver_pid = read(rep / "pid.json")["pid"]
    assert info["pid"] == solver_pid == exit_data["pid"]
    if accepted:
        rec = read(path / "complete.json")
        assert rec["pid"] == read(path / "pid.json")["pid"] == solver_pid
    else:
        assert not (path / "complete.json").exists()
    return dict(
        run=info["label"],
        accepted=accepted,
        reason="solver process verified" if accepted else "venv proxy PID differs from solver",
        proxy=rec["launcher_separate"] if accepted else True,
        field=info["field"],
        observations=len(samples),
        last_cpu_s=samples[-1]["cpu"],
        solver_exit_cpu_s=exit_data["cpu"]["user"] + exit_data["cpu"]["system"],
        sampled_max=max(v["rss"] for v in samples),
        solver_peak=exit_data["mem"]["peak_wset"],
        sample_digest=sha(path / "samples.json"),
        solver_digest=sha(rep / "worker.json"),
    )


def process(names):
    all_rows = {k: [] for k in ("frames", "stages", "threads", "counters")}
    events = []
    summaries = []
    monitored = []
    rejected = ROOT / "failed-venv-proxy"
    if rejected.exists():
        monitored.append(identity(rejected, rejected / "replay", False))
    for name in names:
        folder = ROOT / name
        info = read(folder / "identity.json")
        metrics = read(folder / "complete.json")
        assert info["label"] == name and metrics["observers"] == HASHES
        assert metrics["pid"] == info["pid"] and info["source"] == sha(RAW / name / "worker.json")
        rep = folder / "replay" if name in SEPARATE else RAW / "attempts" / name
        assert info["reproduced"] == sha(rep / "worker.json")
        monitored.append(identity(folder, rep, True))
        stages, traces = stage_info(folder, info)
        native = scheduler(folder, info)
        start = info["begin"]
        samples = read(folder / "samples.json")
        assert len(samples) == metrics["samples"]
        data = [
            dict(
                offset_s=r["t"] - start,
                cpu_s=r["cpu"],
                sys_s=r["system"],
                rss=r["rss"],
                private=r["commit"],
                available=r["available"],
                switches=r["switches"],
                threads=r["threads"],
                host_busy_s=r["host"],
                read_bytes=r["read"],
                write_bytes=r["write"],
                faults=r["faults"],
            )
            for r in samples
        ]
        for k, vals in [
            ("frames", traces),
            ("stages", stages),
            ("threads", native),
            ("counters", data),
        ]:
            all_rows[k].extend(dict(run=name, **v) for v in vals)
        orig = read(RAW / name / "done.json")
        initial = read(RAW / name / "worker.json")["begin"] - orig["start_timer"]
        with (RAW / name / "samples.csv").open(encoding="utf8", newline="") as f:
            prior = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
        for tag, signal, base in (("prior", prior, initial), ("replay", data, 0)):
            hits = list(ranges(signal, base, name, tag, stages, native))
            events.extend(hits)
            inside = [r for r in hits if r["kind"] == "flat"]
            summaries.append(
                dict(
                    run=name,
                    source=tag,
                    field=info["field"],
                    budget=info["threads"],
                    backend=info["backend"],
                    solve_s=(info["end"] - start)
                    if tag == "replay"
                    else read(RAW / name / "worker.json")["solver_s"],
                    observations=len(signal),
                    flat_intervals=len(inside),
                    longest_flat_s=max((r["duration_s"] for r in inside), default=0.0),
                    median_step_s=st.median(
                        b["offset_s"] - a["offset_s"] for a, b in zip(signal, signal[1:])
                    ),
                    python=len(stages) if tag == "replay" else None,
                    scheduler=len(native) if tag == "replay" else None,
                )
            )
        print(
            name,
            "frames",
            len(stages),
            "states",
            len(native),
            "flat prior/replay",
            *(round(v["longest_flat_s"], 4) for v in summaries[-2:]),
        )
    for key, values in all_rows.items():
        write("latency/" + key, values, zipped=True)
    write("latency/pid_check", monitored)
    write("latency/events", events)
    write("latency/summary", summaries)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--partial", action="store_true")
    args = cli.parse_args()
    labels = [*SEPARATE, *(f"air{f}t4-{k}" for f in HIGH for k in ("s-auto", "lu"))]
    process([n for n in labels if not args.partial or (ROOT / n / "complete.json").exists()])
