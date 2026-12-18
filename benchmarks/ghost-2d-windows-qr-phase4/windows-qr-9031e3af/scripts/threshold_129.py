"""Check the one-angle admission boundary against the saved original matrix row.

This is an independent high-precision diagnostic on the stored coefficients,
without changing or rerunning either the solve or its checks.
"""

import hashlib
import struct
from decimal import Decimal as D

from decimal_row import evidence
from tables import OUT, read_table, write
from verify import unique

WINDOWS = OUT / "replay" / "windows"
SOURCE = "coatSkewP3-w-off"
DIRECTIONS = (128, 129, 205)


def digest(rows, k):
    h = hashlib.sha256()
    for v in rows:
        h.update(struct.pack("<dd", float(v[k + "_re"]), float(v[k + "_im"])))
    return "C-" + h.hexdigest()


def export():
    from config import RAW, read
    from metrics import fetch

    for a in DIRECTIONS:
        for draw in ("omit", "include"):
            name = f"S{draw}{a}-w-off"
            p = RAW / name
            block = read(p / "worker.json")["batches"][1]
            assert block["count"] == 1 and block["pol"] == "HH"
            x, b = (fetch(p, block, k)[:, 0] for k in ("x", "b"))
            entries = [
                dict(index=i, x_re=u.real, x_im=u.imag, b_re=v.real, b_im=v.imag)
                for i, (u, v) in enumerate(zip(x, b, strict=True))
            ]
            write("vectors/" + name, entries, WINDOWS, True)


def verify_boundary(create=False):
    ident = unique("row_check/identity", "run", OUT)[SOURCE,]
    matrix = list(read_table("row_check/" + SOURCE))
    assert int(ident["peak_row"]) == 2842 and len(matrix) == int(ident["n"])
    events = unique("batches", "run pol start", WINDOWS)
    runs = unique("runs", "run", WINDOWS)
    original = unique("runs", "run", OUT)[SOURCE,]
    results = []
    for angle in DIRECTIONS:
        rhs = set()
        for draw in ("omit", "include"):
            key = f"S{draw}{angle}"
            name = key + "-w-off"
            batch = events[name, "HH", "0"]
            assert batch["count"] == "1" and batch["mesh"] == ident["mesh"]
            assert runs[name,]["snapshot"] == original["snapshot"]
            rhs.add(batch["rhs"])
            source = unique("columns/" + key + "-lu", "run pol position", WINDOWS)[name, "HH", "0"]
            assert float(source["angle"]) == angle
            cols = list(read_table("vectors/" + name, WINDOWS))
            assert digest(cols, "x") == batch["solution"] and digest(cols, "b") == batch["rhs"]
            for a, b in zip(cols, matrix, strict=True):
                assert a["index"] == b["index"]
                a.update({k: b[k] for k in ("a_re", "a_im", "norm_re", "norm_im")})
            target = cols[int(ident["peak_row"])]
            details = dict(
                ident, den=source["p_den"], target_re=target["b_re"], target_im=target["b_im"]
            )
            p, q = (evidence(details, cols, prec) for prec in (56, 80))
            assert abs(D(p["physical"]) - D(q["physical"])) < D("1e-44")
            assert p["above_limit"] == q["above_limit"]
            results.append(
                dict(
                    run=name,
                    angle=angle,
                    draw=draw,
                    row=ident["peak_row"],
                    all_row_max=source["physical"],
                    row_56=p["physical"],
                    row_80=q["physical"],
                    numerator_80=q["numerator"],
                    denominator_80=q["denominator"],
                    row_above=q["above_limit"],
                    margin=D(q["physical"]) - D("1e-12"),
                )
            )
        assert len(rhs) == 1
    if create:
        for r in results:
            r["margin"] = str(r["margin"])
        write("precision", results, WINDOWS)
    assert [{k: str(v) for k, v in t.items()} for t in results] == list(
        read_table("precision", WINDOWS)
    )
    for t in results:
        print(
            t["run"],
            "max",
            format(float(t["all_row_max"]), ".8g"),
            "row",
            t["row"],
            format(D(t["row_80"]), ".12E"),
            t["row_above"],
        )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    export()
    verify_boundary(True)
