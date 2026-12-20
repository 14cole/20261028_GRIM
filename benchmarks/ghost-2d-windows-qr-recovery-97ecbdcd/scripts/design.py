"""Frozen numerical designs. The unit of comparison is an identical discretization and angle request."""

from config import ROOT, PHASE4, read, dump, FITS

PLANS = ROOT / "plans"
PRIORITY = (5, 13, 19, 32, 53, 54, 55, 93, 94, 95, 96, 97, 98, 20, 21, 22, 23)
SEED = 923641


def case(
    key,
    name="coatLarge",
    threads=4,
    freq=1.0,
    degree=1,
    width=256,
    start=0,
    count=361,
    tiles=False,
    seed=None,
    **extra,
):
    assert 0 < count <= 361 and start + count <= 361 and 1 <= width <= 256
    return dict(
        key=key,
        case=name,
        threads=threads,
        freq=float(freq),
        degree=degree,
        width=width,
        start=start,
        count=count,
        tiles=tiles,
        seed=seed,
        **extra,
    )


def capture(spec, arm, fit, rhs="auto", label=None, profile="capture", **extra):
    spec = dict(spec)
    key = spec["key"]
    return dict(
        spec,
        arm=arm,
        mode=FITS[fit],
        rhs=rhs,
        profile=profile,
        label=label or f"{key}-{arm}{fit}" + ("D" if rhs == "off" else ""),
        **extra,
    )


def audit(spec, fits="swt", arms="BQR", direct="", extra=(), storage=None):
    jobs = [capture(spec, a, f) for f in fits for a in arms]
    jobs.extend(capture(spec, a, f, "off") for f in direct for a in arms)
    jobs.extend(extra)
    ref = spec.copy()
    ref.update(tiles=False, seed=None)
    ref.pop("draws", None)
    storage = storage or ("split" if spec["case"] == "coatLarge" and spec["degree"] == 3 else "memory")
    jobs.append(
        capture(
            ref,
            "B",
            "s",
            "off",
            spec["key"] + "-lu",
            profile="lu",
            sources=[j["label"] for j in jobs],
            disk=storage != "memory",
            separate=storage in ("split", "mapped"),
            mapped=storage == "mapped",
        )
    )
    return jobs


def save(name, jobs):
    PLANS.mkdir(exist_ok=True)
    p = PLANS / (name + ".json")
    assert len({j["label"] for j in jobs}) == len(jobs)
    if p.exists():
        assert read(p) == jobs
    else:
        dump(p, jobs)
    print(name, len(jobs))


def group(i):
    return read(PHASE4 / "failures" / "groups" / f"F{i:03}.json")


def from_group(i, mode, key, threads=None, **kw):
    r = group(i)
    v = r["requests"][mode]
    return case(
        key,
        r["case"],
        threads or r["threads"],
        r["frequency_GHz"],
        r["degree"],
        v["configured_batch_width"],
        v["first_degree"],
        v["angles"],
        **kw,
    )


def core():
    save(
        "00-check",
        audit(case("probe", "coatHighN56", 4, degree=3, width=31, start=198, count=32, seed=SEED), "w"),
    )
    for t in (1, 4):
        save(f"01-primary{t}", audit(case(f"primary{t}", threads=t, seed=SEED), "wts", direct="wt"))
        reg = []
        reg += audit(case(f"half{t}", threads=t, freq=0.5, width=128, seed=SEED), "ws")
        reg += audit(case(f"nested100t{t}", "n5_100", t, seed=SEED), "ws")
        reg += audit(case(f"tiled{t}", threads=t, tiles=True, seed=SEED), "sw")
        reg += audit(case(f"nested200t{t}", "n5_200", t, seed=SEED), "ws")
        save(f"02-linux{t}", reg)
        strict = case(f"strict400t{t}", "n5_400", t, seed=SEED, expect_condition=True)
        save(
            f"03-strict{t}",
            [capture(strict, a, f) for f in "ws" for a in "BQR"]
            + [
                capture(
                    strict,
                    "B",
                    "s",
                    "off",
                    label=f"strict400t{t}-dense",
                    profile="plain",
                    factorization="dense",
                )
            ],
        )
        save(
            f"04-diag{t}", audit(case(f"nested400t{t}", "n5_400", t, seed=SEED, diagnostic=True), "ws")
        )


if __name__ == "__main__":
    core()
