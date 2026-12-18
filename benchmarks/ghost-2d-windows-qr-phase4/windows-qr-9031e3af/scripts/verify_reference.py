"""Replay the selected reference-sensitive observables from portable vector data."""

import hashlib
import struct
from collections import defaultdict
from decimal import Decimal, localcontext

from tables import OUT, read_table
from trace_checks import z
from verify import GATES, close, unique


def pack(x):
    return Decimal.from_float(x.real), Decimal.from_float(x.imag)


def number(x):
    return complex(float(x[0]), float(x[1]))


def inner(a, b):
    real = imag = Decimal(0)
    for u, v in zip(a, b, strict=True):
        x, y = pack(u)
        m, n = pack(v)
        real += x * m - y * n
        imag += x * n + y * m
    return real, imag


def subtract(a, b):
    return a[0] - b[0], a[1] - b[1]


def check_delta(details, folder, cases):
    records = unique(folder + "delta", "case", OUT)
    assert 2 * len(records) == len(details)
    for (case,), r in records.items():
        data = []
        ref = []
        peak = float(r["peak"])
        for key in cases:
            tag = key + "-" + case
            cur = details[tag,]
            ref.append(cur)
            assert cur["mesh"] == r["mesh"]
            assert cur["matrix"] == r["matrix" + cur["threads"]]
            data.append([{k: z(v, k) for k in "bylzr"} for v in read_table(folder + tag)])
        v4, v1 = data
        assert ref[0]["peak"] == r["peak"]
        v = [{k: z(t, k) for k in ("q", "d", "a1", "a4")} for t in read_table(folder + "delta-" + case)]
        n = int(r["n"])
        assert len(v) == n == len(v1) == len(v4)
        assert all((u["b"], u["l"]) == (w["b"], w["l"]) for u, w in zip(v1, v4, strict=True))
        idx = int(r["row"])
        assert idx == max(range(n), key=lambda i: abs(v1[i]["z"] * v[i]["d"]))
        assert 0 <= int(r["changed_rows"]) <= min(n, int(r["changed"])) and int(r["changed"]) <= n * n
        row = number(
            subtract(
                inner([x["a4"] for x in v], [x["y"] for x in v4]),
                inner([x["a1"] for x in v], [x["y"] for x in v4]),
            )
        )
        assert abs(row - v[idx]["d"]) < 1e-26 * float(ref[0]["norm_den"])
        actual = z(ref[1], "original") - z(ref[0], "original")

        def values(a, k):
            return [x[k] for x in a]

        def diff(a, k, b, c):
            return number(subtract(inner(a, values(k, c)), inner(a, values(b, c))))

        z1 = values(v1, "z")
        projected = diff(values(v1, "l"), v1, v4, "y")
        assembly = number(inner(z1, values(v, "d")))
        rounding = diff(z1, v4, v1, "r")
        dual = diff(values(v, "q"), v1, v4, "y")
        closure = projected - (assembly + rounding + dual)
        assert abs(closure) / peak < 1e-20
        for key, w in (
            ("assembly", assembly),
            ("rounding", rounding),
            ("dual", dual),
            ("projection", actual - projected),
            ("change", actual),
            ("closure", closure),
        ):
            assert abs(z(r, key) - w) / peak < 1e-24, (case, key, z(r, key), w)
            close(abs(z(r, key)) / peak, r[key])
    print(
        "Verified",
        len(records),
        "decompositions of the change in dense reference field between thread budgets.",
    )


def check_group(folder, cases, nref, nsens):
    details = unique(folder + "reference", "tag", OUT)
    checks = unique(folder + "fields", "tag run", OUT)
    refs = defaultdict(dict)
    watched = {v["angle"] for v in details.values()}
    captured = {}
    for lu in {r["ref"] for r in details.values()}:
        for r in read_table("dense/" + lu):
            refs[lu, r["pol"]][r["angle"]] = complex(float(r["real"]), float(r["imag"]))
        for r in read_table("columns/" + lu):
            if r["angle"] in watched:
                captured[r["run"], r["pol"], r["angle"]] = r
    with localcontext() as ctx:
        ctx.prec = 85
        for (tag,), r in details.items():
            data = {k: [] for k in "abylzr"}
            for i, v in enumerate(read_table(folder + tag)):
                assert i == int(v["index"])
                for k in data:
                    data[k].append(z(v, k))
            assert all(len(v) == int(r["n"]) for v in data.values())
            for j, k in (("vector", "b"), ("functional", "l"), ("coefficients", "y")):
                assert (
                    "C-"
                    + hashlib.sha256(
                        b"".join(struct.pack("<dd", w.real, w.imag) for w in data[k])
                    ).hexdigest()
                    == r[j]
                )
            source = refs[r["ref"], r["pol"]]
            assert source[r["angle"]] == z(r, "original")
            peak = float(r["peak"])
            close(max(map(abs, source.values())), peak)
            idx = int(r["row"])
            assert idx == max(
                range(len(data["r"])), key=lambda i: abs(data["r"][i]) * abs(data["z"][i])
            )
            check = number(subtract(pack(data["b"][idx]), inner(data["a"], data["y"])))
            assert abs(check - data["r"][idx]) / float(r["norm_den"]) < 1e-27
            lu = inner(data["l"], data["y"])
            change = inner(data["z"], data["r"])
            # Compensated products have one final binary64 rounding.
            assert abs(number(lu) - z(r, "reprojected")) / peak <= 1e-15
            assert abs(number(change) - z(r, "response")) / peak <= 1e-26
            close(abs(z(r, "response")) / peak, r["dual_gap"])
            assert z(r, "reprojected") + z(r, "response") == z(r, "estimated")
            for (u, run), v in checks.items():
                if u != tag:
                    continue
                t = captured[run, r["pol"], r["angle"]]
                observed = complex(float(t["real"]), float(t["imag"]))
                assert observed == z(v, "delivered")
                close(t["field"], v["original"])
                assert int(v["over"]) == int(float(t["field"]) > GATES["field"])
                alt = number(subtract(subtract(pack(observed), lu), change))
                assert abs(alt - z(v, "estimate_delta")) / peak < 1e-24
                close(abs(alt) / peak, v["estimated"])
        check_delta(details, folder, cases)
    assert len(details) == nref and len(checks) == nsens
    print(
        f"Recomputed {len(details)} dense reference projections and {len(checks)} sensitivity evaluations at 85 decimal digits."
    )


def check_reference():
    check_group("roundoff/", ("coatHighP3", "coatHighP3t1"), 8, 20)
    check_group("roundoff56/", ("again56t4", "again56t1"), 16, 96)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    check_reference()
