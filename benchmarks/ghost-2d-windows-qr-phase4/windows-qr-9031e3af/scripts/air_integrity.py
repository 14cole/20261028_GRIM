"""Independently stream and compare airfoil arrays across Windows thread budgets.

No solver or NumPy required. Work in small chunks so the private array files
are never loaded into process memory as a set. Compare the bytes in addition
to checking both declared SHA-256 digests.
"""

import ast
import hashlib
import math
import os
from pathlib import Path

from tables import OUT, read_table, write
from verify import read, unique

DATA = "airfoil/budget_integrity"
BUDGETS = (1, 4)
VARIANTS = ("s-auto", "s-qr", "w-auto", "w-qr")
PARTS = {"b": "rhs", "x": "solution", "r": "retained_r"}


def pair_stream(paths, shape, reported, field=False):
    size = math.prod(shape) * 16
    hashes = [hashlib.sha256(), hashlib.sha256()]
    layouts = []
    same = True
    with paths[0].open("rb") as a, paths[1].open("rb") as b:
        for f in (a, b):
            assert f.read(8) == b"\x93NUMPY\x01\x00"
            n = int.from_bytes(f.read(2), "little")
            header = ast.literal_eval(f.read(n).decode("latin-1"))
            assert header["shape"] == shape and header["descr"] == "<c16"
            layouts.append("F" if header["fortran_order"] else "C")
        if field:
            assert layouts == ["C", "C"]
        for i in range(0, size, 2**20):
            expected = min(2**20, size - i)
            u, v = a.read(expected), b.read(expected)
            assert len(u) == len(v) == expected
            if u != v:
                same = False
            hashes[0].update(u)
            hashes[1].update(v)
        assert a.read(1) == b.read(1) == b""
    for layout, h, label in zip(layouts, hashes, reported, strict=True):
        assert ("" if field else layout + "-") + h.hexdigest() == label
    assert (same and layouts[0] == layouts[1]) == (reported[0] == reported[1])
    return size, same and layouts[0] == layouts[1]


def build(raw):
    rows = []
    for freq in range(1, 11):
        for profile in VARIANTS:
            labels = [f"air{freq}t{t}-{profile}" for t in BUDGETS]
            paths = [raw / k for k in labels]
            worker = [read(f / "worker.json") for f in paths]
            assert all(read(f / "done.json")["exit"] == 0 for f in paths)
            assert read(paths[0] / "input.json") == read(paths[1] / "input.json")
            assert worker[0]["snapshot"] == worker[1]["snapshot"]
            assert [v["job"]["threads"] for v in worker] == list(BUDGETS)
            for u, v in zip(*(w["batches"] for w in worker), strict=True):
                keys = "index pol n start count mesh".split()
                assert all(u[k] == v[k] for k in keys)
                ix = u["index"]
                row = dict(
                    freq=freq, variant=profile, one=labels[0], four=labels[1], **{k: u[k] for k in keys}
                )
                for short, name in PARTS.items():
                    size, same = pair_stream(
                        [p / f"{ix}-{short}.npy" for p in paths],
                        (u["n"], u["count"]),
                        [u[name], v[name]],
                    )
                    row[name + "_1"] = u[name]
                    row[name + "_4"] = v[name]
                    row[name + "_identical"] = same
                    row["array_bytes"] = size
                rows.append(row)
            hashes = [w["field_sha"] for w in worker]
            size, same = pair_stream([p / "fields.npy" for p in paths], (361, 2), hashes, True)
            for r in rows[-len(worker[0]["batches"]) :]:
                r.update(field_1=hashes[0], field_4=hashes[1], field_identical=same, field_bytes=size)
        print(f"{freq} GHz checked", flush=True)
    write(DATA, rows)
    print(
        2 * sum(r["array_bytes"] * 3 + (r["field_bytes"] if r["index"] == 0 else 0) for r in rows),
        "payload bytes read",
    )
    print(
        sum(not all(r[k + "_identical"] for k in (*PARTS.values(), "field")) for r in rows),
        "different batches",
    )


def verify_air():
    runs = unique("runs", "run", OUT)
    batches = unique("batches", "run index", OUT)
    observed = set()
    for r in read_table(DATA):
        i = int(r["freq"])
        v = r["variant"]
        ix = r["index"]
        key = (i, v, int(ix))
        assert key not in observed
        observed.add(key)
        for t, label in zip(BUDGETS, ("one", "four"), strict=True):
            k = f"air{i}t{t}-{v}"
            w = runs[k,]
            assert r[label] == k and int(w["threads"]) == t and w["profile"] == "capture"
            a = batches[k, ix]
            assert all(a[n] == r[n] for n in "pol n start count mesh".split())
            for n in PARTS.values():
                assert r[f"{n}_{t}"] == a[n]
            assert r[f"field_{t}"] == w["field"]
        assert int(r["array_bytes"]) == 16 * int(r["n"]) * int(r["count"])
        assert int(r["field_bytes"]) == 16 * 722
        for n in (*PARTS.values(), "field"):
            assert (r[n + "_1"] == r[n + "_4"]) == (r[n + "_identical"] == "True")
    assert observed == {(i, v, k) for i in range(1, 11) for v in VARIANTS for k in range(4)}
    print("Verified cross-budget source fingerprints for", len(observed), "pairs of batches.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    build(Path(os.environ["QR_RAW"]))
