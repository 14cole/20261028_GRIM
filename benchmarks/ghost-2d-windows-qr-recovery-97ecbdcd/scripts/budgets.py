"""Compare physical results and forecasts at fixed operator settings across budgets and revisions."""

from collections import defaultdict
from itertools import combinations

import numpy as np

from config import RAW, POL, read
from columns import fields
from audit import unpack, ranges
from tables import read_table, write


def material():
    matched = defaultdict(dict)
    cost = defaultdict(dict)
    accuracy = {(v["run"], v["pol"]): v for v in read_table("accuracy")}
    for v in read_table("runs"):
        if v["profile"] != "capture":
            continue
        k = v["run"]
        if (k, "VV") not in accuracy:
            continue
        j = read(RAW / k / "job.json")["job"]
        key = tuple(
            j[x]
            for x in (
                "case",
                "degree",
                "freq",
                "width",
                "count",
                "start",
                "mode",
                "rhs",
                "tiles",
                "seed",
            )
        ) + (tuple(j.get("draws") or []),)
        matched[(key, j["arm"])].setdefault(j["threads"], k)
        cost[(j["key"], j["mode"], j["rhs"])][j["arm"]] = v
    paired = []
    crossings = []
    tiles = []
    forecasts = []
    for (key, arm), items in matched.items():
        if len(items) != 2:
            continue
        a, b = items[1], items[4]
        assert read(RAW / a / "input.json") == read(RAW / b / "input.json")
        x, y = fields(a), fields(b)
        for i, p in enumerate(POL):
            v, z = accuracy[a, p], accuracy[b, p]
            assert v["mesh"] == z["mesh"]
            denom = max(float(v["peak"]), float(z["peak"]))
            delta = abs(x[:, i] - y[:, i]) / denom
            record = dict(
                one=a,
                four=b,
                case=key[0],
                arm=arm,
                mode=key[6],
                pol=p,
                mesh=v["mesh"],
                degree=key[1],
                freq=key[2],
                width=key[3],
                start=key[5],
                angles=key[4],
                rhs=key[7],
                equal_field=np.array_equal(x[:, i], y[:, i]),
                max_change=delta.max(),
                at=int(np.argmax(delta)) + key[5],
            )
            for label in ("physical", "equilibrated", "field"):
                aa = unpack(v[label + "_mask"])
                bb = unpack(z[label + "_mask"])
                record[label + "_changes"] = len(aa ^ bb)
                record[label + "_mask"] = ranges(aa ^ bb)
            refa = fields(v["lu"])[:, i]
            refb = fields(z["lu"])[:, i]
            record["same_dense"] = np.array_equal(refa, refb)
            record["delta_dense"] = max(abs(refa - refb)) / denom
            miss1 = abs(x[:, i] - refa) / max(abs(refa))
            miss4 = abs(y[:, i] - refb) / max(abs(refb))
            condition = (miss1 > 1.0e-10) != (miss4 > 1.0e-10)
            assert int(condition.sum()) == record["field_changes"]
            for at in np.flatnonzero(condition):
                crossings.append(
                    dict(
                        one=a,
                        four=b,
                        pol=p,
                        angle=int(at) + key[5],
                        field1=miss1[at],
                        field4=miss4[at],
                        same_solution_field=record["equal_field"],
                        dense1=v["lu"],
                        dense4=z["lu"],
                        field1_vs_dense4=abs(x[at, i] - refb[at]) / max(abs(refb)),
                        field4_vs_dense1=abs(y[at, i] - refa[at]) / max(abs(refa)),
                    )
                )
            paired.append(record)
            files = [RAW / name / f"validation-{p}.npz" for name in (a, b)]
            if all(t.is_file() for t in files):
                with (
                    np.load(files[0], allow_pickle=False) as r,
                    np.load(files[1], allow_pickle=False) as s,
                ):
                    ids, ia, ib = np.intersect1d(
                        r["ids"], s["ids"], return_indices=True
                    )
                    tiles.append(
                        dict(
                            one=a,
                            four=b,
                            pol=p,
                            one_rows=len(r["ids"]),
                            four_rows=len(s["ids"]),
                            overlap=len(ids),
                            identical_order=np.array_equal(r["ids"], s["ids"]),
                            max_coefficient_change=np.max(
                                abs(r["values"][ia] - s["values"][ib]), initial=0.0
                            ),
                            max_error_bound_change=np.max(abs(r["error"] - s["error"])),
                            nonzero_tails=int(
                                np.sum(r["tail"] != 0) + np.sum(s["tail"] != 0)
                            ),
                        )
                    )
    for _, items in cost.items():
        for left, right in combinations(sorted(items), 2):
            if right != "R":
                continue
            a, b = items[left], items[right]
            rec = dict(
                control=a["run"],
                candidate=b["run"],
                threads=a["threads"],
                mode=a["mode"],
                case=a["case"],
                backend=b["backend"],
                same_backend=a["backend"] == b["backend"],
            )
            for k in "forecast_MiB planned_scratch storage_MiB op_MiB inv_MiB coefficients tile_channel_coefficients queries tile_channel_queries max_rank inv_rank".split():
                if b[k] and a[k]:
                    rec[k + "_control"] = float(a[k])
                    rec[k + "_candidate"] = float(b[k])
                    rec[k + "_delta"] = float(b[k]) - float(a[k])
            forecasts.append(rec)
    write("budget_comparisons", paired)
    write("budget_crossings", crossings, zipped=True)
    write("tile_rows", tiles)
    write("forecast_comparisons", forecasts)
    print(
        len(paired),
        "matched channels",
        len(tiles),
        "sampled tile channels",
        len(forecasts),
        "forecast contrasts",
    )


if __name__ == "__main__":
    material()
