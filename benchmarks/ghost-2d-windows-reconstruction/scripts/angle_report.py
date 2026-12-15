"""Join per-column independent HH checks to the actual disposition of each captured column."""

import numpy as np
from common import OUT, load


def dispositions(label):
    data = load(OUT / label / "batches.json")
    assert len(data) == 4 and [b["start"] for b in data] == [0, 256, 0, 256]
    outcome = []
    for b in data[2:]:
        events = b["events"]
        check = next((e for e in events if e["name"] == "checked" and e["caller"] == "solve"), None)
        repaired = next((e for e in events if e["name"] == "repaired"), None)
        ret = any(
            e["name"] == "solve" and check and e["t"] > check["t"] and e["columns"] == b["count"]
            for e in events
        )
        bad = set(check["bad"]) if check else set()
        if repaired:
            assert repaired["columns"] == len(bad)
        for i in range(b["count"]):
            if ret:
                outcome.append("retry-failed" if i in bad else "retry-other")
            elif repaired and i in bad:
                outcome.append("corrected")
            elif check:
                assert i not in bad
                outcome.append("passed")
            else:
                outcome.append("direct")
    assert len(outcome) == 361
    return outcome


def angular_detail(name, case, series):
    reference = series[name][case][:, 1]
    scale = float(np.max(abs(reference)))
    assert scale > 0
    outcomes = {}
    for record in load(OUT / name / "angles.json"):
        label = "capture-" + case + "-" + record["mode"]
        if label not in outcomes:
            outcomes[label] = dispositions(label)
        idx = record["angle"]
        diff = series[label][case][idx, 1] - reference[idx]
        yield dict(
            reference=name,
            case=case,
            **record,
            action=outcomes[label][idx],
            delta_real=float(diff.real),
            delta_imag=float(diff.imag),
            normalized=float(abs(diff) / scale),
        )
