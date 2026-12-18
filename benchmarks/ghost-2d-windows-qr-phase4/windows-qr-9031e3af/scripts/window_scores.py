"""Evaluate the window heuristic only on the available real short repeats."""

from collections import Counter

from tables import read_table, write
from verify import GATES, OUT, close, unique


def assess(emit=False):
    gate = GATES["field"]
    predictions = unique("tests/window_screen", "key angle start width", OUT)
    runs = unique("subsets/runs", "run", OUT)
    acc = unique("subsets/accuracy", "run pol", OUT)
    from verify import ROOT, read

    modes = {(k, m): k for k, m in (("coatHighP2", "s"), ("coatHighP3", "t"), ("coatHighP3t1", "t"))}
    for extra in (ROOT / "coarse-probes.json", ROOT / "boundary-probes.json"):
        if extra.exists():
            modes.update({(k.rsplit("-", 1)[0], v[0]): k for k, v in read(extra).items()})
    observed = []
    eligible = (
        (n, r, m, sid)
        for (n,), r in runs.items()
        if r["profile"] == "lu"
        for (k, m), sid in modes.items()
        if r["parent"] == k
    )
    for name, run, initial, search_id in eligible:
        if run["angles"] != "32" or not run["order"].startswith("start"):
            continue
        start = run["order"][5:].split("x")[0]
        auto = name[:-2] + initial + "-auto"
        enabled = name[:-2] + initial + "-qr"
        if (auto,) not in runs or (enabled,) not in runs:
            continue
        byangle = {
            (a["run"], a["angle"]): a for a in read_table("subsets/columns/" + name) if a["pol"] == "HH"
        }
        ref = acc[auto, "HH"]
        for (label, angle), col in byangle.items():
            if label != auto:
                continue
            search = search_id, angle, start, run["width"]
            if search not in predictions:
                continue
            pred = predictions[search]
            if pred["state"] != "screened":
                continue
            close(ref["parent_peak"], pred["peak"])
            before = float(col["field"])
            after = float(byangle[enabled, angle]["field"])
            local = float(ref["peak"])
            peak = float(ref["parent_peak"])
            ratio = local / peak
            predicted = float(pred["estimate_local"])
            regression = (
                after > gate and before <= gate and after * ratio > gate and before * ratio <= gate
            )
            estimate = (
                predicted <= gate
                and float(pred["estimate"]) <= gate
                and float(pred["full_support"]) > gate
            )
            observed.append(
                dict(
                    lu=name,
                    auto=auto,
                    support=enabled,
                    key=run["parent"],
                    pol="HH",
                    angle=angle,
                    width=run["width"],
                    start=start,
                    parent_peak=peak,
                    local_peak=local,
                    screen_local_peak=pred["local"],
                    estimated_auto=predicted,
                    actual_auto=before,
                    actual_support=after,
                    absolute_gap=abs(before - predicted),
                    predicted=int(estimate),
                    confirmed=int(regression),
                )
            )
    assert observed
    observed.sort(key=lambda r: (r["lu"], r["auto"], int(r["angle"])))
    if emit:
        write("tests/window_trials", observed)
    else:
        for u, v in zip(observed, read_table("tests/window_trials"), strict=True):
            assert {k: str(t) for k, t in u.items()} == v
    print(
        "Window screen on",
        len(observed),
        "observations, predicted and actual",
        dict(Counter((v["predicted"], v["confirmed"]) for v in observed)),
        "max absolute difference",
        max(v["absolute_gap"] for v in observed),
    )


if __name__ == "__main__":
    assess(True)
