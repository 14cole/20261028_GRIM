"""Supplemental short sweeps. Preserve both local-peak and original-peak field tests."""

import argparse

from columns import audit as columns
from config import (
    FIELD,
    LIB,
    LIMIT,
    MAIN,
    POL,
    RAW,
    ROOT,
    dump,
    fingerprint_inputs,
    patched,
    read,
)
from design import audit, task
from extract import fields, validate_inputs
from resources import activity, get
from tables import OUT, write

DEST = ROOT / "subsets"


def specification():
    pairs = []
    for n in (4, 1):
        pairs.append(
            (
                task("smallQR" + str(n), threads=n, width=28, order="prefix32"),
                ["t-auto", "t-qr", "w-auto", "w-qr", "w-off", "t-off"],
                "main" + str(n),
            )
        )
    for key, m, sz in [("short31", 28, 31), ("short32", 32, 32), ("short44", 44, 44)]:
        pairs.append(
            (task(key, width=m, order=f"prefix{sz}"), ["t-auto", "t-qr", "w-auto", "w-qr"], "main4")
        )
    pairs.append((task("single74", order="start74x1"), ["s-auto", "s-qr", "t-qr", "w-qr"], "main4"))
    pairs.append(
        (task("high1", "coatHigh", order="start277x1"), ["s-auto", "s-qr", "w-qr", "t-qr"], "coatHigh4")
    )
    pairs.append(
        (
            task("high105", "coatHigh", order="start256x105", width=105),
            ["s-off", "s-auto", "s-qr", "w-qr"],
            "coatHigh4",
        )
    )
    return pairs


def plan(name, items):
    jobs = []
    DEST.mkdir(parents=True, exist_ok=True)
    for cell, variants, parent in items:
        for j in audit(cell, variants):
            jobs.append(dict(j, parent=parent))
    path = DEST / (name + ".json")
    if path.exists():
        assert jobs == read(path)
    else:
        dump(path, jobs)
    return jobs


def compact(files, folder):
    results = []
    fingerprints = []
    info = []
    blocks = []
    factors = []
    summaries = []
    native = []
    proposals = []
    for f in files:
        for j in read(f):
            label = j["label"]
            path = RAW / label
            d = read(path / "done.json")
            w = read(path / "worker.json")
            m = read(path / "meta.json")
            lib = read(path / "native.json")
            assert d["job"] == j == w["job"] and d["revision"] == MAIN and d["exit"] == 0
            expected = fingerprint_inputs(patched(j["path"]))
            adapter = validate_inputs(j, d, expected)
            assert lib["sha256"] == LIB and lib["limit"] == LIMIT and lib["cutoff"] == 1024
            assert w["pid"] == d["pid"] == lib["pid"] and w["backend"] == m["linear_backend"]
            assert m["quality_gate"]["passed"] and m["condition_est_computed"]
            desc = read(path / "input.json")
            prior = RAW / (j["parent"] + "-lu")
            base = read(prior / "input.json")
            assert dict(desc, angles=base["angles"]) == base
            opts = read(path / "options.json")
            assert m["execution_options"] == opts or (
                j.get("disk")
                and dict(m["execution_options"], angle_batch_size=opts["angle_batch_size"]) == opts
                and m["execution_options"]["angle_batch_size"] <= opts["angle_batch_size"]
            )
            assert opts["assembly_threads"] == opts["blas_threads"] == j["threads"]
            assert len(desc["angles"]) < 361
            n = len(desc["angles"])
            for p in POL:
                events = [b for b in w["batches"] if b["pol"] == p]
                assert [i for b in events for i in range(b["start"], b["start"] + b["count"])] == list(
                    range(n)
                )
                channel = m["channel_metadata"][p]
                sw = channel["sweep_compression"][0]
                assert sw["input_columns"] == n
                ff = (channel.get("compressed_factors") or [{}])[0]
                h = ff.get("compressed", {})
                assert (
                    not h
                    or h.get("operator") != "hmatrix"
                    or (
                        h["block_integrity"]
                        and h["extended_cluster_limit"] == 1024
                        and ff["exact_sample_row_limit"] == LIMIT
                    )
                )
                factors.append(
                    dict(
                        run=label,
                        pol=p,
                        **sw,
                        **get(
                            h,
                            "experiment max_rank retained_bytes geometry_coefficients geometry_queries shared_query_targets tolerance validation_seed near_bytes far_bytes dense_interaction_lists interaction_lists direct_svd_lists",
                        ),
                    )
                )
            for b in w["batches"]:
                fingerprints.append(
                    dict(run=label, **{k: v for k, v in b.items() if k not in ("sweep", "checks")})
                )
            for b in w["checks"]:
                native.append(dict(run=label, **b))
            for b in w["proposals"]:
                proposals.append(dict(run=label, **b))
            stats = activity(path, d)
            times = m["runtime_profile"]["stage_seconds"]
            info.append(
                dict(
                    run=label,
                    plan=f.stem,
                    adapter=adapter,
                    parent=j["parent"],
                    **get(j, "case threads freq degree width order variant profile"),
                    snapshot=w["snapshot"],
                    n=w["dofs"],
                    angles=n,
                    field=w["field_sha"],
                    backend=w["backend"],
                    solver_s=w["solver_s"],
                    calls=len(w["qr"]),
                    checks=len(w["checks"]),
                    angular_s=times.get("rhs_compression"),
                    assembly_s=times.get("compressed_assembly"),
                    factor_s=times.get("factorization"),
                    **get(d, "wall_s cpu_s peak_MiB peak_commit_MiB scratch_peak"),
                    **stats,
                )
            )
            if j["profile"] != "lu":
                continue
            a, parts, values, refs = columns(label)
            blocks.extend(parts)
            write("columns/" + label, values, folder, True)
            write("dense/" + label, refs, folder, True)
            orig = fields(prior.name)
            lookup = [base["angles"].index(x) for x in desc["angles"]]
            ref = fields(label)
            for r in a:
                i = POL.index(r["pol"])
                v = fields(r["run"])[:, i]
                den = max(abs(orig[:, i]))
                e = abs(v - ref[:, i]) / den
                f_abs = abs(v - orig[lookup, i]) / den
                r.update(
                    parent=prior.name,
                    parent_peak=den,
                    parent_scaled_peak=max(e),
                    parent_scaled_miss=int(sum(e > FIELD)),
                    vs_original=max(f_abs),
                    original_miss=int(sum(f_abs > FIELD)),
                    dense_variation=max(abs(ref[:, i] - orig[lookup, i])) / den,
                )
            results.extend(a)
            for name in j["sources"]:
                pair = [t for t in a if t["run"] == name]
                assert len(pair) == 2
                row = dict(
                    run=name,
                    lu=label,
                    angles=n,
                    max_equilibrated=max(t["equilibrated"] for t in pair),
                    e_miss=sum(t["equilibrated_miss"] for t in pair),
                    p_miss=sum(t["physical_miss"] for t in pair),
                    field_miss=sum(t["field_miss"] for t in pair),
                    field_miss_parent_peak=sum(t["parent_scaled_miss"] for t in pair),
                    field_miss_parent_LU=sum(t["original_miss"] for t in pair),
                )
                summaries.append(row)
                print(
                    name,
                    n,
                    row["e_miss"],
                    row["field_miss_parent_LU"],
                    f"{row['max_equilibrated']:.3g}",
                )
    for name, x in (
        ("batches", fingerprints),
        ("runs", info),
        ("factors", factors),
        ("sections", blocks),
        ("accuracy", results),
        ("summary", summaries),
        ("native", native),
        ("proposals", proposals),
    ):
        if x:
            write(name, x, folder, zipped=name == "native")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--make", action="store_true")
    args = p.parse_args()
    if args.make:
        print(len(plan("first", specification())))
    else:
        compact(sorted(DEST.glob("*.json")), OUT / "subsets")
