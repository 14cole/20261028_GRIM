"""Build a self-contained numerical viewer for the archived request labels."""

import json
from collections import defaultdict
from functools import lru_cache
from config import ROOT, FIELD, LIMIT
from tables import read_table


@lru_cache(maxsize=3)
def records(key):
    data = defaultdict(list)
    for r in read_table("columns/" + key + "-lu"):
        data[r["run"], r["pol"]].append(r)
    return data


def build():
    trace = {}
    catalogue = []
    for v in read_table("failure_groups"):
        if v["request"] != "full":
            continue
        key = v["key"]
        fit = v["fit"]
        pol = v["pol"]
        met = v["metric"]
        label = "-".join((key, fit, pol, met))
        if label not in trace:
            r = records(key)
            a = {}
            for code in ("B", "Q", "R", "D"):
                name = key + "-" + ("R" + fit + "D" if code == "D" else code + fit)
                if (name, pol) not in r:
                    assert code == "D"
                    continue
                block = r[name, pol]
                assert [int(row["angle"]) for row in block] == list(range(361))
                a[code] = [float(row[met]) for row in block]
                if code == "R" and met != "field":
                    for term in ("retained", "operator"):
                        a[term] = [float(row[term + "_" + met[0]]) for row in block]
            trace[label] = dict(columns=a, gate=FIELD if met == "field" else LIMIT)
        row = {
            k: v[k]
            for k in "id case key fit pol metric degree threads freq classification priority target R_reproduced R_reproduced_mask R_at".split()
        }
        row["label"] = label
        catalogue.append(row)
    catalogue.sort(key=lambda x: (x["priority"] != "True", x["id"]))
    data = json.dumps(
        dict(catalogue=catalogue, trace=trace), allow_nan=False, separators=(",", ":")
    )
    text = (ROOT / "scripts" / "viewer.html").read_text(encoding="utf8")
    assert "</" not in data and text.count("JSON_DATA") == 1
    (ROOT / "REVIEW.html").write_text(
        text.replace("JSON_DATA", data), encoding="utf8", newline="\n"
    )
    print(len(catalogue), "groups", len(trace), "distinct plotted comparisons")


if __name__ == "__main__":
    build()
