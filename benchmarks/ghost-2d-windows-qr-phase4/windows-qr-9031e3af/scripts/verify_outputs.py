"""Verify fields of plain timings from links or independent delta records."""

from collections import defaultdict
from functools import lru_cache

from series_proof import prove
from tables import OUT, read_table
from verify import GATES, POLS, close, field_hash, unique


def field(r):
    return complex(float(r["real"]), float(r["imag"]))


@lru_cache(maxsize=4)
def maps(reference):
    lu = defaultdict(list)
    inputs = defaultdict(list)
    for row in read_table("dense/" + reference):
        lu[row["pol"]].append(field(row))
    for row in read_table("columns/" + reference):
        inputs[row["run"], row["pol"]].append(field(row))
    return lu, inputs


def compare(v, delta, meta, source):
    h = v["run"]
    if v["same_field"] == "True":
        assert h not in delta and v["field"] == source["field"] and float(v["change"]) == 0
        for p in POLS:
            a = meta[v["capture"], p]
            assert a["lu"] == v["ref"]
            assert int(a["field_miss"]) == int(v[p + "_missed"])
            close(a["field"], v[p + "_peak"])
        return
    branches = defaultdict(list)
    deviation = defaultdict(list)
    y, x = maps(v["ref"])
    difference = []
    for row in delta[h]:
        p = row["pol"]
        i = int(row["position"])
        assert i == len(branches[p]) and row["capture"] == v["capture"]
        z = field(row)
        branches[p].append(z)
        peak = meta[v["capture"], p]["peak"]
        exact = abs(z - y[p][i]) / float(peak)
        change = abs(z - x[v["capture"], p][i]) / float(peak)
        close(exact, row["field"])
        close(change, row["delta_from_capture"])
        deviation[p].append(exact)
        difference.append(change)
    assert v["field"] != source["field"] and field_hash(branches) == v["field"]
    close(max(difference), v["change"])
    for p in POLS:
        assert len(branches[p]) == int(meta[v["capture"], p]["columns"])
        close(max(deviation[p]), v[p + "_peak"])
        assert sum(z > GATES["field"] for z in deviation[p]) == int(v[p + "_missed"])


def check_outputs(runs, stats, subset="all"):
    for series in ("isolated", "pilot", "whole", "follow", "one", "recheck"):
        if subset not in ("all", series):
            continue
        loc = OUT if series == "isolated" else OUT / "series" / series
        differences = defaultdict(list)
        changed = set()
        count = 0
        if (loc / "timed_differences.csv.gz").is_file():
            for row in read_table("timed_differences", loc):
                differences[row["run"]].append(row)
        if series == "isolated":
            items = unique("timed_fields", "run", OUT)
            assert {k[0] for k in items} == {k for k, r in runs.items() if r["profile"] == "plain"}
            for (name,), v in items.items():
                full = runs[name]
                assert all(v[k] == full[k] for k in ("capture", "ref", "same_field"))
                if v["same_field"] != "True":
                    changed.add(name)
                compare(
                    dict(v, field=full["field"], change=v["delta"]),
                    differences,
                    stats,
                    runs[v["capture"]],
                )
                count += 1
        else:
            for step in read_table("steps", loc):
                name = step["label"]
                src = step["source"]
                if step["same_field"] != "True":
                    changed.add(name)
                reading = dict(
                    step,
                    run=name,
                    capture=src,
                    ref=stats[src, "VV"]["lu"],
                    VV_peak=step["VV"],
                    HH_peak=step["HH"],
                    change=step["max_field_change"],
                )
                assert int(step["field_misses"]) == int(step["VV_missed"]) + int(step["HH_missed"])
                compare(reading, differences, stats, runs[src])
                count += 1
            prove(series, stats, differences)
        assert changed == set(differences)
        print(
            f"{series} · {count:,} timed or linked field outputs, {len(changed)} differing hashes rechecked."
        )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    check_outputs({r["run"]: r for r in read_table("runs")}, unique("accuracy", "run pol", OUT))
