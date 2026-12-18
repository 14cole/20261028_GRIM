"""Compare unmodified, disabled and enabled fingerprints without invoking GHOST."""

import numpy as np

from config import RAW, read
from tables import OUT, write


def pair(a, b, group):
    x, y = [read(RAW / z / "worker.json") for z in (a, b)]
    assert read(RAW / a / "input.json") == read(RAW / b / "input.json")
    same = {}
    assert x["job"]["threads"] == y["job"]["threads"]
    for k in ("mesh", "rhs", "solution", "retained_r"):
        parts = [r[k] == s[k] for r, s in zip(x["batches"], y["batches"], strict=True)]
        same[k + "_matching"] = sum(parts)
        same[k + "_identical"] = all(parts)
    assert same["mesh_identical"] and same["rhs_identical"]
    field = x["field_sha"] == y["field_sha"]
    qa = [v.get("sweep", {}) for v in x["batches"]]
    qb = [v.get("sweep", {}) for v in y["batches"]]
    differing = sorted(
        {
            key
            for u, v in zip(qa, qb, strict=True)
            for key in set(u) | set(v)
            if u.get(key) != v.get(key)
        }
    )
    if group in ("disabled", "direct") and a.startswith("main"):
        assert same["solution_identical"] and same["retained_r_identical"] and field, (a, b)
        assert set(differing) <= {"max_reconstructed_backward_error"}, (a, b, differing)
    return dict(
        control=a,
        candidate=b,
        group=group,
        batches=len(qa),
        **same,
        fields_identical=field,
        events_identical=qa == qb,
        different_event_keys=differing,
    )


def compare(jobs):
    pairs = []
    for j in jobs:
        if j["profile"] != "capture" or j["path"] in ("auto", "off"):
            continue
        key = j["key"].replace("switch", "main")
        name = key + "-" + j["variant"][0] + ("-off" if j["path"].endswith("off") else "-auto")
        if (RAW / name / "done.json").exists():
            group = (
                "disabled"
                if j["path"] in ("idle", "idleoff")
                else "direct"
                if j["path"] == "qroff"
                else "enabled"
            )
            pairs.append(pair(name, j["label"], group))
    return pairs


def primary(n):
    name = "switch" + str(n)
    plan = read(OUT.parent / "plans" / "04-switch.json")
    result = compare([j for j in plan if j["key"] == name])
    assert len(result) == 12
    for a, b in zip(
        read(RAW / f"main{n}-lu" / "worker.json")["batches"],
        read(RAW / f"{name}-lu" / "worker.json")["batches"],
        strict=True,
    ):
        assert all(a[k] == b[k] for k in ("mesh", "rhs", "solution", "lu_physical", "lu_equilibrated"))
    for r in result:
        if r["group"] == "enabled":
            continue
        for i in range(4):
            left = RAW / f"main{n}-lu" / f"comparison-{r['control']}-{i}.npz"
            right = RAW / f"{name}-lu" / f"comparison-{r['candidate']}-{i}.npz"
            with np.load(left, allow_pickle=False) as x, np.load(right, allow_pickle=False) as y:
                assert x.files == y.files and all(np.array_equal(x[k], y[k]) for k in x.files)
    print("primary", n, "dense solves and every unaffected column metric identical")
    return result


if __name__ == "__main__":
    jobs = [
        j
        for p in sorted((OUT.parent / "plans").glob("*.json"))
        for j in read(p)
        if (RAW / j["label"] / "done.json").exists()
    ]
    for n in (1, 4):
        primary(n)
    results = compare(jobs)
    write("identity", results)
    print(len(results), "comparisons")
