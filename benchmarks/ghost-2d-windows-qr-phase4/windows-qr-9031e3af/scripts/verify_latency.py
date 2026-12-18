"""Offline timing-event checks on diagnostic replays only."""

import json
from collections import defaultdict

from tables import OUT, read_table
from verify import close, unique


def verify_latency():
    from wait_windows import produce

    produce(check=True)
    ref = unique("runs", "run", OUT)
    summary = unique("latency/summary", "run source", OUT)
    assert sum(t == "replay" for _, t in summary) == 8 and len(summary) == 16
    linked = set()
    for r in read_table("latency/pid_check"):
        k = r["run"]
        assert r["field"] == ref[k,]["field"]
        if r["accepted"] == "True":
            assert k not in linked and float(r["last_cpu_s"]) > 0
            assert int(r["observations"]) == int(summary[k, "replay"]["observations"])
            assert 0 < int(r["sampled_max"]) <= int(r["solver_peak"])
            linked.add(k)
        else:
            assert k == "storagememory-s-auto" and r["proxy"] == "True"
    assert linked == {k for k, t in summary if t == "replay"}
    events = defaultdict(list)
    for row in read_table("latency/events"):
        key = row["run"], row["source"]
        assert key in summary
        events[key].append(row)
        close(float(row["end_s"]) - float(row["start_s"]), row["duration_s"])
        assert sum(json.loads(row["main_states"]).values()) == int(row["thread_samples"])
        assert sum(json.loads(row["stage_counts"]).values()) == int(row["snapshots"])
        if row["kind"] == "flat":
            assert float(row["cpu_s"]) == 0 and float(row["duration_s"]) >= 0.5
    traces = unique("latency/frames", "run stack", OUT)
    observed = {}
    for cat, total in [("threads", "scheduler"), ("stages", "python"), ("counters", "observations")]:
        data = defaultdict(list)
        for v in read_table("latency/" + cat):
            n = v["run"]
            if cat == "stages":
                if v["main"]:
                    assert (n, v["main"]) in traces
                assert all((n, str(i)) in traces for i in json.loads(v["stack_ids"]))
            elif cat == "threads":
                assert sum(json.loads(v["states"]).values()) == int(v["threads"])
            data[n].append(v)
        for k, v in data.items():
            assert len(v) == int(summary[k, "replay"][total])
            field = "offset_s" if cat == "counters" else "time_s"
            ts = [float(x[field]) for x in v]
            assert ts == sorted(ts)
        observed[cat] = data
    for key, s in summary.items():
        name, source = key
        assert ref[name,]["field"] == s["field"] and ref[name,]["threads"] == s["budget"]
        records = [v for v in events[key] if v["kind"] == "flat"]
        assert len(records) == int(s["flat_intervals"])
        close(max([float(v["duration_s"]) for v in records] or [0]), s["longest_flat_s"])
        if source == "prior":
            continue
        assert all(name in data for data in observed.values())
        for v in records:
            lo, hi = float(v["start_s"]), float(v["end_s"])
            window = [u for u in observed["counters"][name] if lo <= float(u["offset_s"]) <= hi]
            assert len(window) == int(v["samples"]) and len({t["cpu_s"] for t in window}) == 1
            after = next((u for u in observed["counters"][name] if float(u["offset_s"]) > hi), None)
            if after:
                close(float(after["offset_s"]) - hi, v["following_s"])
                for key_io in ("read_bytes", "write_bytes"):
                    assert int(v["following_" + key_io]) == int(after[key_io]) - int(window[-1][key_io])
            for cat, code in (("threads", "state_gap_s"), ("stages", "python_gap_s")):
                ts = [
                    lo,
                    *[
                        float(x["time_s"])
                        for x in observed[cat][name]
                        if lo <= float(x["time_s"]) <= hi
                    ],
                    hi,
                ]
                close(max(z - x for x, z in zip(ts, ts[1:])), v[code])
            for k in ("faults", "read_bytes", "write_bytes"):
                assert int(v[k]) == int(window[-1][k]) - int(window[0][k])
    print("Checked eight diagnostic repeats and all their recorded flat-CPU intervals.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    verify_latency()
