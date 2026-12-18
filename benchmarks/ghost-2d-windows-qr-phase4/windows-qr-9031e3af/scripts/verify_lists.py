"""Recompute list routes, rank estimates and exact byte accounting offline."""

import argparse
import hashlib
import json
from collections import defaultdict

from tables import OUT, read_table, write
from verify import ROOT, read, unique

DIR = OUT / "interaction_lists"
MIB = 2**20


def compare_or_write(tag, records, create):
    if create:
        write(tag, records, DIR)
    assert [{k: str(v) if v is not None else "" for k, v in row.items()} for row in records] == list(
        read_table(tag, DIR)
    )


def check_lists(create=False):
    replay = unique("replay", "run", DIR)
    controls = unique("runs", "run", OUT)
    limits = read(DIR / "limits.json")
    assert limits == dict(
        DENSE_LIST_ENTRIES=1 << 20,
        DENSE_LIST_FRACTION=0.5,
        DIRECT_SVD_ENTRIES=1 << 18,
        DIRECT_SVD_WIDTH=320,
        PILOT_LISTS=8,
        EXTENDED_CLUSTER_LIMIT=1024,
    )
    driver = (ROOT / "scripts" / "interaction_lists.py").read_bytes().replace(b"\r\n", b"\n")
    blocks = defaultdict(lambda: defaultdict(list))
    for v in read_table("waves", DIR):
        blocks[v["run"]][v["pol"]].append(v)
    operators = unique("operators", "run pol", DIR)
    records = []
    levels = []
    groups = defaultdict(dict)
    for (label,), info in replay.items():
        a = controls[label,]
        assert info["field"] == a["field"] and info["input"] == a["snapshot"]
        assert (
            hashlib.sha256(json.dumps(json.loads(info["solutions"])).encode()).hexdigest()
            == a["hash_x"]
        )
        assert info["driver"] == hashlib.sha256(driver).hexdigest()
        heads = blocks[label]
        assert set(heads) == {"VV", "HH"}
        # The task tree, pilot identities and measured rank for the joint solve
        # must agree across the two polarizations. Individual stored ranks may differ.
        bk = defaultdict(list)
        for left, right in zip(heads["VV"], heads["HH"], strict=True):
            for k in (
                "level",
                "cluster",
                "pilot",
                "wave_index",
                "guess",
                "height",
                "width",
                "ranges",
                "start",
                "stop",
                "columns_sha256",
                "calibration_rank",
                "queries",
                "coefficients",
            ):
                assert left[k] == right[k]
            if left["calibration_rank"] and left["dense"] == right["dense"] == "False":
                assert int(left["calibration_rank"]) == max(int(left["rank"]), int(right["rank"]))
            bk[int(left["level"])].append(left)
        previous = int(16 * float(heads["VV"][0]["density"]))
        finer = None
        for lev, entries in sorted(bk.items(), reverse=True):
            ordered = sorted(entries, key=lambda x: int(x["start"]))
            step = max(1, len(ordered) // 8)
            pilots = {v["cluster"] for v in ordered[::step][:8]}
            assert {v["cluster"] for v in entries if v["pilot"] == "True"} == pilots
            pilot_ranks = [
                int(v["calibration_rank"])
                for v in entries
                if v["pilot"] == "True" and v["calibration_rank"]
            ]
            later = int(1.1 * max(pilot_ranks)) + 8 if pilot_ranks else previous
            for v in entries:
                assert int(v["guess"]) == (previous if v["pilot"] == "True" else later)
                m, w = int(v["height"]), int(v["width"])
                direct = (
                    m * w <= limits["DENSE_LIST_ENTRIES"]
                    and int(v["guess"]) * (m + w) >= limits["DENSE_LIST_FRACTION"] * m * w
                )
                if direct:
                    assert not v["calibration_rank"] and int(v["coefficients"]) == m * w
                else:
                    assert v["calibration_rank"]
            ranks = [int(v["calibration_rank"]) for v in entries if v["calibration_rank"]]
            largest = max(ranks) if ranks else None
            levels.append(
                dict(
                    run=label,
                    level=lev,
                    clusters=len(entries),
                    pilot=len(pilots),
                    pilot_guess=previous,
                    pilot_max=max(pilot_ranks, default=None),
                    main_guess=later,
                    max_calibration=largest,
                    exact_calls=sum(not v["calibration_rank"] for v in entries),
                    cap=sum(v["route"] == "direct_cap" for v in entries),
                    coefficients=sum(int(v["coefficients"]) for v in entries),
                )
            )
            if largest is not None:
                rate = max(1.0, min(3.0, largest / finer)) if finer else 1.5
                previous, finer = int(rate * largest) + 8, max(largest, 1)
        byshape = {}
        for pol, seq in heads.items():
            op = operators[label, pol]
            assert int(op["geometry_coefficients"]) == int(a["coefficients"])
            assert int(op["geometry_queries"]) == int(a["queries"])
            assert int(op["shared_query_targets"]) == 2
            assert len(seq) == int(op["interaction_lists"]) + int(op["dense_interaction_lists"])
            assert max(int(v["rank"]) for v in seq) == int(op["max_rank"])
            assert sum(v["route"] == "direct_svd" for v in seq) == int(op["direct_svd_lists"])
            dense = thin = excess = 0
            for v in seq:
                m, w = int(v["height"]), int(v["width"])
                assert int(v["stop"]) - int(v["start"]) == m
                bypass = not v["calibration_rank"]
                cap = m * w > limits["DIRECT_SVD_ENTRIES"] or min(m, w) > limits["DIRECT_SVD_WIDTH"]
                raw = v["dense"] == "True"
                rank = int(v["rank"])
                if bypass:
                    route = "direct_cap" if cap else "direct_exact" if raw else "direct_svd"
                    if cap:
                        assert raw
                else:
                    route = "cross_exact" if raw else "cross"
                assert v["route"] == route
                size = 16 * (m * w if raw else rank * (m + w)) + 8 * (w + int(v["ranges"]) + 1)
                assert size == int(v["storage"])
                shape = (pol, v["cluster"], v["start"], v["stop"], v["columns_sha256"])
                assert shape not in byshape
                byshape[shape] = v
                if raw:
                    dense += size
                    excess += 1
                else:
                    thin += size
            assert excess == int(op["dense_interaction_lists"]) and thin == int(op["far_bytes"])
            records.append(
                dict(
                    run=label,
                    pol=pol,
                    all_lists=len(seq),
                    dense=excess,
                    near_only=int(op["near_bytes"]) - dense,
                    dense_far=dense,
                    compressed_far=thin,
                    other=int(op["retained_bytes"]) - int(op["near_bytes"]) - thin,
                    total=int(op["retained_bytes"]),
                    direct_svd=int(op["direct_svd_lists"]),
                    far_coefficients=sum(int(v["coefficients"]) for v in seq),
                )
            )
        groups[a["key"]][a["variant"]] = byshape
    differences = []
    for key, series in groups.items():
        baseline = series["s-qr"]
        for v, data in series.items():
            if v == "s-qr":
                continue
            assert set(data) == set(baseline)
            routes = defaultdict(list)
            for k in baseline:
                left, right = baseline[k], data[k]
                routes[left["route"], right["route"]].append((left, right))
            for (a, b), pairs in sorted(routes.items()):
                changes = sum(int(y["storage"]) - int(x["storage"]) for x, y in pairs)
                differences.append(
                    dict(
                        key=key,
                        alternative=v,
                        before=a,
                        after=b,
                        blocks=len(pairs),
                        delta_bytes=changes,
                        delta_MiB=changes / MIB,
                    )
                )
    for n, table in (("levels", levels), ("storage", records), ("changes", differences)):
        compare_or_write(n, table, create)
    print(
        len(replay),
        "verified assembly replays,",
        sum(v["all_lists"] for v in records),
        "far lists and",
        len(levels),
        "calibration levels.",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    cli = argparse.ArgumentParser()
    cli.add_argument("--create", action="store_true")
    check_lists(cli.parse_args().create)
