"""Rederive the kit's Linux checks. Keep the Windows measurements independent."""

import hashlib
import json
import math
import re
from collections import defaultdict

import numpy as np

from config import FIELD, LIMIT, POL, RAW, read, fingerprint_inputs
from audit import ranges
from tables import write, read_table
from columns import fields

KIT = RAW / "kit" / "linux"
PAIRS = [
    ("full100", "nested100t", "original", "weighted"),
    ("full200", "nested200t", "original", "weighted"),
    ("full400", "nested400t", "original", "weighted"),
    ("half", "half", "base", "fixed"),
    ("tiled", "tiled", "orig", "checked"),
]


def load(tag):
    data = read(KIT / "raw" / (tag + ".json"))
    v = np.load(KIT / "raw" / (tag + ".npy"), allow_pickle=False)
    assert v.shape == (361, 2) and np.isfinite(v).all() and v.dtype == np.complex128
    assert hashlib.sha256(v.tobytes()).hexdigest() == data["digest"]
    return data, v


def both(t, group, name, one, two, reference, comparison, win, linux):
    lu, y = load(group + "-lu")
    suffix = "s" if group == "tiled" else "w"
    key = name + str(t)
    if not (RAW / (key + "-lu") / "done.json").exists():
        return
    winy = fields(key + "-lu")
    sources = [("B", one, suffix), ("R", two, suffix)]
    if group != "tiled":
        sources.append(("R", "standard", "s"))
    for arm, end, f in sources:
        tag = group + "-" + end
        claim = reference[tag]
        meta, z = load(tag)
        fold = key + "-" + arm + f
        job = read(RAW / fold / "job.json")["job"]
        w = read(RAW / fold / "worker.json")
        m = read(RAW / fold / "meta.json")
        assert meta["snapshot"] == w["snapshot"] == lu["snapshot"]
        assert (
            meta["angles"] == job["count"] == 361
            and meta["f"] == job["freq"]
            and meta["p"] == job["degree"]
        )
        assert (
            w["dofs"] == meta["dofs"] == lu["dofs"] and w["backend"] == meta["backend"]
        )
        assert (
            int(meta["options"].get("batch", 256)) == job["width"]
            and meta["options"]["rhs"] == job["rhs"]
        )
        assert (
            meta["tree"] == ("base" if arm == "B" else "review")
            and int(meta["options"].get("t", 1)) == 1
        )
        if group != "tiled":
            assert all(u["experiment"] == job["mode"] for u in meta["operators"])
        wx = fields(fold)
        peaks = np.max(abs(y), axis=0)
        delta = abs(z - y) / peaks[None, :]
        dense_delta = abs(winy - y) / peaks[None, :]
        win_delta = abs(wx - winy) / abs(winy).max(axis=0)
        cross = abs(wx - z) / peaks[None, :]
        alignment = lu["checks"][tag]
        be = [
            np.concatenate([b[i] for b in alignment]).reshape((2, 361))
            for i in range(2)
        ]
        assert np.isfinite(be).all() and np.min(be) >= 0
        assert sum([v.size for v in be]) == 1444
        assert max(be[0].flat) == float(claim["physical"]) and max(be[1].flat) == float(
            claim["scaled"]
        )
        assert math.isclose(
            float(np.max(delta)), float(claim["field"]), rel_tol=1e-12, abs_tol=1e-18
        )
        assert int(np.sum(np.maximum(*be) > LIMIT)) == int(claim["num_miss"])
        for i, pol in enumerate(POL):
            side = meta["operators"][i]
            current = m["channel_metadata"][pol]["compressed_factors"][0]
            h = current["compressed"]
            assert meta["val_seed"][i] == h.get("validation_seed")
            vals = win[(fold, pol)]
            assert len(vals) == 361
            r = dict(
                case=group,
                linux_run=tag,
                windows_run=fold,
                pol=pol,
                threads=t,
                fit=job["mode"],
                arm=arm,
                backend=meta["backend"],
                dofs=w["dofs"],
                linux_gate=meta["gate"],
                windows_gate=w["gate"],
                diagnostic=bool(job.get("diagnostic")),
                linux_condition=meta["cond"],
                windows_condition=m["condition_est_max"],
                linux_coefficients=side.get("geometry_coefficients"),
                windows_coefficients=h.get("geometry_coefficients"),
                linux_rank=side.get("max_rank"),
                windows_rank=h.get("max_rank"),
                linux_corrected=meta.get("refine", [{}, {}])[i].get(
                    "retained_corrected_columns", 0
                ),
                windows_corrected=current.get("retained_corrected_columns", 0),
                validation_seed=h.get("validation_seed"),
                dense_delta=float(dense_delta[:, i].max()),
                solution_field_delta=float(cross[:, i].max()),
            )
            for metric, a, b, limit in [
                (
                    "physical",
                    be[0][i],
                    np.array([float(v["physical"]) for v in vals]),
                    LIMIT,
                ),
                (
                    "equilibrated",
                    be[1][i],
                    np.array([float(v["equilibrated"]) for v in vals]),
                    LIMIT,
                ),
                ("field", delta[:, i], win_delta[:, i], FIELD),
            ]:
                miss = a > limit
                bad = b > limit
                r.update(
                    {
                        metric + "_linux": max(a),
                        metric + "_windows": max(b),
                        metric + "_linux_miss": int(miss.sum()),
                        metric + "_windows_miss": int(bad.sum()),
                        metric + "_both": int(np.count_nonzero(miss & bad)),
                        metric + "_linux_mask": ranges(np.flatnonzero(miss)),
                        metric + "_windows_mask": ranges(np.flatnonzero(bad)),
                    }
                )
            comparison.append(r)
            if t == 1:
                for k in range(361):
                    linux.append(
                        dict(
                            tag=tag,
                            pol=pol,
                            angle=k,
                            physical=be[0][i, k],
                            equilibrated=be[1][i, k],
                            field=delta[k, i],
                            dense_real=y[k, i].real,
                            dense_imag=y[k, i].imag,
                            real=z[k, i].real,
                            imag=z[k, i].imag,
                            peak=peaks[i],
                        )
                    )


def main():
    roots = {r["tag"]: r for r in read_table("comparisons", KIT)}
    pair = []
    ref = []
    for group, name, b, r in PAIRS:
        for t in (1, 4):
            win = defaultdict(list)
            if not (RAW / f"{name}{t}-lu" / "done.json").is_file():
                continue
            for v in read_table("columns/" + name + str(t) + "-lu"):
                win[(v["run"], v["pol"])].append(v)
            both(t, group, name, b, r, roots, pair, win, ref)
    write("linux_pairs", pair)
    write("linux_columns", ref, zipped=True)
    reject = []
    for path in sorted(RAW.glob("strict400t*/rejection.json")):
        r = read(path)
        d = r["record"]
        j = r["job"]
        assert (
            d["inputs"] == fingerprint_inputs() and d["exit"] and j["expect_condition"]
        )
        m = re.search(r"condition_est_max=(\S+) exceeds limit (\S+)", r["detail"])
        assert m and float(m[1]) > float(m[2]) == 1e6
        reject.append(
            dict(
                run=j["label"],
                arm=j["arm"],
                mode=j["mode"],
                threads=j["threads"],
                reason=r["detail"],
                elapsed=d["wall_s"],
                cpu=d["system_s"] + d["user_s"],
                peak_MiB=d["rss_peak"] / 2**20,
                exit=d["exit"],
                config=json.dumps(j, separators=(",", ":")),
            )
        )
    write("strict_rejections", reject)
    print(
        len(pair),
        "Linux to Windows channel comparisons",
        len(ref),
        "Linux columns",
        len(reject),
        "strict rejections",
    )


if __name__ == "__main__":
    main()
