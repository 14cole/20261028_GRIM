"""Separate changes in the delivered field from failures already present without angular compression."""

from collections import defaultdict
from functools import lru_cache

import numpy as np

from config import RAW, POL, FIELD, read
from tables import read_table, write
from audit import ranges, unpack
from columns import fields


@lru_cache(maxsize=12)
def load(name):
    return fields(name)


@lru_cache(maxsize=24)
def descriptor(name):
    return read(RAW / name / "input.json")


def lookup():
    s = defaultdict(list)
    for item in read_table("runs"):
        if item["profile"] != "capture":
            continue
        name = item["run"]
        j = read(RAW / name / "job.json")["job"]
        key = tuple(
            j.get(k)
            for k in (
                "case",
                "degree",
                "freq",
                "threads",
                "tiles",
                "seed",
                "width",
                "start",
                "count",
                "mode",
                "arm",
            )
        ) + (tuple(j.get("draws") or []),)
        s[key, j["rhs"]].append(name)
    return s


def follow():
    mapping = lookup()
    accuracy = {(x["run"], x["pol"]): x for x in read_table("accuracy")}
    factors = {(x["run"], x["pol"]): x for x in read_table("factors")}
    reports = []
    records = []
    masks = []
    policy = "operator experiment validation_seed max_rank retained_bytes geometry_coefficients coefficient_fraction sampled_rows tolerance".split()
    candidates = (
        (key, name)
        for (key, rhs), jobs in mapping.items()
        if rhs == "auto"
        for name in jobs
    )
    for key, name in candidates:
        if (name, "VV") not in accuracy:
            continue
        options = [
            item for item in mapping.get((key, "off"), []) if (item, "VV") in accuracy
        ]
        if not options:
            continue
        # Keep each full repeat. Prefer a direct control sharing its exact LU audit.
        off = min(
            options,
            key=lambda v: (accuracy[v, "VV"]["lu"] != accuracy[name, "VV"]["lu"], v),
        )
        for i, pol in enumerate(POL):
            x = accuracy[name, pol]
            y = accuracy[off, pol]
            assert descriptor(name) == descriptor(off)
            assert x["mesh"] == y["mesh"]
            lu, ref = x["lu"], y["lu"]
            assert descriptor(lu) == descriptor(ref) == descriptor(name)
            v, u = load(name)[:, i], load(off)[:, i]
            a, b = load(lu)[:, i], load(ref)[:, i]
            norm = max(abs(a))
            f1, f2 = factors[name, pol], factors[off, pol]
            data = dict(
                run=name,
                direct=off,
                lu=lu,
                direct_lu=ref,
                pol=pol,
                fit=x["mode"],
                arm=x["arm"],
                case=x["case"],
                degree=x["degree"],
                threads=x["threads"],
                width=x["width"],
                freq=x["freq"],
                backend=x["backend"],
                diagnostic=x["diagnostic"],
                same_lu=np.array_equal(a, b),
                same_reported_operator=all(f1[k] == f2[k] for k in policy),
                lu_delta=max(abs(b - a)) / norm,
                direct_corrected=f2["retained_corrected_columns"] or 0,
                auto_corrected=f1["retained_corrected_columns"] or 0,
                direct_field=max(abs(u - a)) / norm,
                auto_field=max(abs(v - a)) / norm,
                reconstruction_delta=max(abs(v - u)) / norm,
            )
            direct = (u - a) / norm
            rec = (v - u) / norm
            allerr = (v - a) / norm
            assert np.allclose(direct + rec, allerr, atol=1e-24, rtol=1e-14)
            failed = np.abs(allerr) > FIELD
            original = np.abs(direct) > FIELD
            assert int(failed.sum()) == int(x["field_miss"])
            angles = np.asarray(descriptor(name)["angles"])
            for tag, mask in [
                ("shared", failed & original),
                ("auto_only", failed & ~original),
                ("direct_only", original & ~failed),
                ("auto", failed),
                ("off", original),
            ]:
                data[tag] = int(mask.sum())
                data[tag + "_mask"] = ranges(angles[mask])
            # Retain each request's own LU for acceptance. The field decomposition
            # above uses the common reference to avoid attributing LU drift to QR.
            old, new = set(), set()
            comparison = {
                k: data[k]
                for k in "run direct lu direct_lu pol arm fit threads freq case backend diagnostic same_lu same_reported_operator".split()
            }
            for name_of_metric in ("physical", "equilibrated", "field", "any"):
                if name_of_metric == "any":
                    direct_set, auto_set = old, new
                else:
                    direct_set = unpack(y[name_of_metric + "_mask"])
                    auto_set = unpack(x[name_of_metric + "_mask"])
                    old.update(direct_set)
                    new.update(auto_set)
                assert len(direct_set) == int(y[name_of_metric + "_miss"])
                assert len(auto_set) == int(x[name_of_metric + "_miss"])
                if name_of_metric == "field" and data["same_lu"]:
                    assert ranges(direct_set) == data["off_mask"]
                    assert ranges(auto_set) == data["auto_mask"]
                for how, which in (
                    ("off", direct_set),
                    ("auto", auto_set),
                    ("both", direct_set & auto_set),
                    ("off_only", direct_set - auto_set),
                    ("auto_only", auto_set - direct_set),
                ):
                    k = name_of_metric + "_" + how
                    comparison[k] = len(which)
                    comparison[k + "_mask"] = ranges(which)
            masks.append(comparison)
            reports.append(data)
            for j in np.flatnonzero(failed | original):
                records.append(
                    dict(
                        run=name,
                        pol=pol,
                        angle=angles[j],
                        auto=abs(allerr[j]),
                        off=abs(direct[j]),
                        delta=abs(rec[j]),
                        auto_real=allerr[j].real,
                        auto_imag=allerr[j].imag,
                        off_real=direct[j].real,
                        off_imag=direct[j].imag,
                        delta_real=rec[j].real,
                        delta_imag=rec[j].imag,
                    )
                )
    write("direct_comparison", reports)
    write("direct_masks", masks)
    write("direct_crossings", records, zipped=True)
    return reports


def triples():
    joined = defaultdict(dict)
    metadata = {r["run"]: r for r in read_table("runs")}
    for row in read_table("combined"):
        joined[(row["key"], row["mode"], row["rhs"])][row["arm"]] = row
    result = []
    for (key, mode, rhs), trio in sorted(joined.items()):
        if set(trio) != set("BQR"):
            continue
        x = trio["R"]
        info = dict(
            key=key,
            case=x["case"],
            freq=x["freq"],
            degree=x["degree"],
            width=x["width"],
            first=x["first"],
            last=x["last"],
            mode=mode,
            rhs=rhs,
            threads=x["threads"],
            backend=x["backend"],
            columns=x["columns"],
            diagnostic=x["diagnostic"],
            n=x["n"],
        )
        for arm, c in sorted(trio.items()):
            name = c["run"]
            r = metadata[name]
            for k in (
                "physical_miss",
                "equilibrated_miss",
                "field_miss",
                "numerical_miss",
                "any_miss",
                "physical",
                "equilibrated",
                "field",
                "gate",
                "accepted",
                "relative_L2",
            ):
                info[arm + "_" + k] = c[k]
            for k in (
                "support_rows_skipped",
                "fallback_columns",
                "retained_corrected_columns",
                "sheet_corrected_columns",
                "max_rank",
                "inv_rank",
                "op_MiB",
                "inv_MiB",
                "coefficients",
                "tile_channel_coefficients",
                "retry_s",
                "corrected_only_s",
            ):
                info[arm + "_" + k] = r[k]
        for arm in "BQ":
            other = metadata[trio[arm]["run"]]
            candidate = metadata[x["run"]]
            assert (
                other["hash_b"] == candidate["hash_b"]
                and other["snapshot"] == candidate["snapshot"]
            )
            info["R_same_field_" + arm] = other["field_hash"] == candidate["field_hash"]
            info["R_same_solution_" + arm] = other["hash_x"] == candidate["hash_x"]
        result.append(info)
    write("triples", result)
    return result


if __name__ == "__main__":
    print(len(follow()), "same-configuration comparisons to compression off")
    print(len(triples()), "matched triplets")
