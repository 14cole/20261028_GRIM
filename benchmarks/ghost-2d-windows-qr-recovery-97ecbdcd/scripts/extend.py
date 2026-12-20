"""Build independent controls, Phase 4 replay and original 10-frequency sweep manifests."""

from collections import defaultdict
from design import case, capture, group, from_group, audit, save, PRIORITY, SEED, PLANS
from config import read, dump

ORDER = list(PRIORITY) + [i for i in range(1, 137) if i not in PRIORITY]
TIMING_ORDERS = ("BQR", "RQB", "QBR", "RBQ", "BRQ", "QRB")


def fit_order(pool):
    return "".join(f for f in "wts" if f in pool)


def phase4():
    mapping = []
    stores = defaultdict(list)
    for modes in (("full",), ("shortest", "active")):
        full = modes[0] == "full"
        groups = defaultdict(list)
        for i in ORDER:
            for mode in modes:
                j = from_group(i, mode, "x")
                groups[tuple(j.values())].append((i, mode))
        for members in groups.values():
            first, which = members[0]
            priority = any(i in PRIORITY for i, _ in members)
            key = ("full" if full else "abbr" + which[0]) + f"{first:03}"
            j = from_group(first, which, key, seed=SEED)
            t = j["threads"]
            fits = fit_order({group(i)["fit"][0] for i, _ in members})
            if full and priority:
                plan = "05-hard" if first not in (19, 20) else f"06-large{j['degree']}"
                actual = "wts"
            elif full:
                plan = "09-plus" if t == 4 else "09-one"
                actual = (
                    fit_order("sw" + fits)
                    if first in (1, 2, 3, 4, 6, 7, 24, 25, 75)
                    else fits
                )
            elif priority:
                plan = "08-small" if j["case"] != "coatLarge" else "08-big"
                actual = fits
            else:
                plan = "10-single" if j["count"] == 1 else "10-mini"
                actual = fits
            is_probe = not full and first == 32 and fits == "w"
            if is_probe:
                key = "probe"
                j["key"] = key
                plan = "00-check"
            additional = []
            if priority and full:
                additional = [capture(j, "R", f, "off") for f in fits]
            storage = "split" if group(first)["unknowns"] >= 9200 else "memory"
            tasks = audit(j, actual, extra=additional, storage=storage)
            if is_probe:
                assert read(PLANS / "00-check.json") == tasks
            else:
                stores[plan].extend(tasks)
            for i, mode in members:
                g = group(i)
                v = g["requests"][mode]
                assert g["threads"] == t and g["frequency_GHz"] == j["freq"]
                assert (
                    v["step_degrees"] == 1
                    and v["last_degree"] == j["start"] + j["count"] - 1
                )
                mapping.append(
                    dict(
                        id=g["id"],
                        request=mode,
                        priority=i in PRIORITY,
                        key=key,
                        plan=plan,
                        fit=g["fit"][0],
                        pol=g["polarization"],
                        metric=g["metric"],
                        classification=g["classification"],
                        prior=v["run"],
                        prior_lu=v["dense_reference"],
                        prior_field=v["field_sha256"],
                        prior_mesh=g["mesh_sha256"],
                        reported=v["gate_misses_in_channel"],
                    )
                )
    assert len({(x["id"], x["request"]) for x in mapping}) == len(mapping) == 408
    m = PLANS.parent / "requests.json"
    if m.exists():
        assert read(m) == mapping
    else:
        dump(m, mapping)
    for k, v in stores.items():
        save(k, v)


def controls():
    for t in (4, 1):
        batches = []
        for name in (
            "small36",
            "small64",
            "small96",
            "coat",
            "coatMag",
            "coatIBC",
            "bodies600",
            "bodies100mm",
            "tilted60",
            "coatSkew",
        ):
            key = f"{name}t{t}"
            batches += audit(case(key, name, t, seed=SEED), "sw")
        for name, degree in (("coatSkew", 1), ("coatMixed", 1), ("coatHighN55", 3)):
            key = f"tiles{name}t{t}"
            batches += audit(
                case(key, name, t, degree=degree, tiles=True, seed=SEED), "sw"
            )
        save(f"07-checks{t}", batches)


def air():
    for n in range(1, 11):
        name = f"air{n}"
        spec4 = case(f"app{n}t4", name, 4, n, seed=SEED)
        spec1 = case(f"app{n}t1", name, 1, n, seed=SEED)
        save(
            f"11-air{n}",
            audit(
                spec4,
                "sw",
                extra=[capture(spec1, a, f) for f in "sw" for a in "BQR"],
                storage="mapped" if n >= 7 else "split" if n >= 5 else "memory",
            ),
        )
    for i, order in enumerate(TIMING_ORDERS, 1):
        jobs = []
        for t in (4, 1) if i % 2 else (1, 4):
            for f in "sw" if (t == 4) == bool(i % 2) else "ws":
                key = f"band{t}{f}r{i}"
                for a in order:
                    steps = [
                        capture(
                            case(f"pt{n}", f"air{n}", t, n),
                            a,
                            f,
                            profile="plain",
                            label=f"F{n}",
                            capture=f"app{n}t{t}-{a}{f}",
                        )
                        for n in range(1, 11)
                    ]
                    jobs.append(
                        capture(
                            case(key, "airfoil", t),
                            a,
                            f,
                            profile="plain",
                            steps=steps,
                            repeat=i,
                            sequence=order,
                            contrast=f"air{t}{f}",
                        )
                    )
        save(f"12-band{i}", jobs)


def timings():
    # Every order has its reverse. The first four reverse pairs are sufficient
    # to balance B:R, Q:R and B:Q if expanding to the final two is impractical.
    cases = {
        "01-primary4": [("primary4", "swt")],
        "01-primary1": [("primary1", "swt")],
        "02-linux4": [
            ("half4", "w"),
            ("tiled4", "s"),
            ("nested100t4", "w"),
            ("nested200t4", "w"),
        ],
        "02-linux1": [
            ("half1", "w"),
            ("tiled1", "s"),
            ("nested100t1", "w"),
            ("nested200t1", "w"),
        ],
        "05-hard": [("full005", "w"), ("full013", "w"), ("full032", "w")],
        "07-checks4": [
            ("tilescoatMixedt4", "s"),
            ("small64t4", "s"),
            ("tilescoatSkewt4", "s"),
        ],
        "07-checks1": [
            ("tilescoatMixedt1", "s"),
            ("small64t1", "s"),
            ("tilescoatSkewt1", "s"),
        ],
    }
    per = defaultdict(list)
    for phase, entries in cases.items():
        data = {j["label"]: j for j in read(PLANS / (phase + ".json"))}
        for key, fits in entries:
            for fit in fits:
                for i, order in enumerate(TIMING_ORDERS, 1):
                    for arm in order:
                        cap = key + "-" + arm + fit
                        spec = data[cap].copy()
                        assert (
                            not spec.get("diagnostic") and spec["profile"] == "capture"
                        )
                        label = f"time{key}r{i}-{arm}{fit}"
                        spec.update(
                            label=label,
                            profile="plain",
                            capture=cap,
                            seed=None,
                            ref=key + "-lu",
                            repeat=i,
                            sequence=order,
                            contrast=key + fit,
                        )
                        cat = (
                            "primary"
                            if key.startswith("primary")
                            else "tile"
                            if "tile" in key.lower() or key.startswith("small")
                            else "extra"
                        )
                        per[f"13-{cat}{i}"].append(spec)
    for name, jobs in per.items():
        save(name, jobs)


if __name__ == "__main__":
    phase4()
    controls()
    air()
    timings()
