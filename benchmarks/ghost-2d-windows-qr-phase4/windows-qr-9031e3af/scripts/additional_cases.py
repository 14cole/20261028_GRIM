"""Choose minimal incident-angle sets for new failures in later studies.

Use the recorded manifests for exact replication. This script can independently
regenerate the design from full-sweep failure positions. It never changes a mesh,
a physical coefficient, a numerical limit or a product setting.
"""

from collections import defaultdict

from design import task
from reduce_case import plan
from tables import read_table
from verify import GATES

PLANS = {
    "15-refinement",
    "16-transfer",
    "17-circle",
    "18-pstress",
    "19-contrast",
    "30-ordermain",
    "33-coarsen",
    "36-neighbors",
    "39-fine",
    "41-boundary",
}


def adapter(run):
    if run["block"] == "41-boundary":
        return "smallerBoundary"
    if run["block"] in ("33-coarsen", "39-fine"):
        return "smallerLadder"
    if run["block"] in ("16-transfer", "17-circle"):
        return "smallerLab"
    return "smaller"


def score(candidate, control, limit):
    after = candidate / limit
    if control is None:
        return after if after > 1 else 0.0
    return min(after, 2 - control / limit) if after > 1 and control <= limit else 0.0


def windows(choices, count):
    # Cover many distinct failures first, then prefer a larger margin.
    remaining = dict(choices)
    picked = []
    while remaining:
        start, rank = None, None
        for i in range(362 - count):
            strengths = [max(values[i : i + count]) for values in remaining.values()]
            matched = [x for x in strengths if x > 0]
            if not matched:
                continue
            value = (len(matched), min(matched), sum(matched), -i)
            if rank is None or value > rank:
                start, rank = i, value
        assert start is not None
        found = [k for k, v in remaining.items() if max(v[start : start + count]) > 0]
        variants = set()
        for k in found:
            variant, other, *_ = k
            variants.add(variant)
            if other:
                variants.add(other)
            del remaining[k]
        picked.append((start, sorted(variants)))
    return picked


def select():
    runs = {r["run"]: r for r in read_table("runs")}
    pending = defaultdict(list)
    for r in read_table("witnesses"):
        record = runs[r["run"]]
        if record["block"] in PLANS:
            pending[r["reference"]].append(r)
    packed = defaultdict(list)
    for lu, observations in sorted(pending.items()):
        spec = runs[lu]
        assert spec["order"] == "grid" and spec["profile"] == "lu"
        full = defaultdict(list)
        for record in read_table("columns/" + lu):
            assert len(full[record["run"], record["pol"]]) == float(record["angle"])
            full[record["run"], record["pol"]].append(record)
        solo = {}
        active = {}
        for r in observations:
            v, p, m, c = r["variant"], r["pol"], r["metric"], r["control"]
            original = full[r["run"], p]
            compare = full[c, p] if c else None
            vals = [
                score(float(x[m]), float(compare[i][m]) if c else None, GATES[m])
                for i, x in enumerate(original)
            ]
            assert len(vals) == 361 and sum(x > 0 for x in vals) == int(r["affected"])
            key = v, runs[c]["variant"] if c else "", p, m
            if not c:
                solo[key] = vals
            if c or int(runs[r["run"]]["support_qr_attempts"]) > 0:
                active[key] = vals
        for cnt, data in ((1, solo), (32, active)):
            for start, variants in windows(data, cnt):
                key = spec["key"]
                scenario = task(
                    f"tiny{key}a{start}x{cnt}",
                    spec["case"],
                    int(spec["threads"]),
                    float(spec["freq"]),
                    int(spec["degree"]),
                    width=256 if cnt == 1 else cnt,
                    order=f"start{start}x{cnt}",
                    storage=spec["storage"],
                )
                packed[adapter(spec)].append((scenario, variants, key))
    return packed


if __name__ == "__main__":
    for name, batch in select().items():
        print(name, len(batch), "cases", len(plan(name, batch)), "jobs")
