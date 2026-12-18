"""Split the test grid into repeatable, serial, separately named blocks."""

from config import FITS, PATHS, ROOT, dump, read

PLANS = ROOT / "plans"
STOCK = ["s-off", "t-off", "w-off", "s-auto", "t-auto", "w-auto"]
ALTERNATIVES = [f"{m}-{k}" for k in ("idleoff", "qroff", "idle", "qr") for m in FITS]
ACTIVE = ["s-auto", "t-auto", "w-auto", "s-qr", "t-qr", "w-qr"]
BROAD = ["s-auto", "w-off", "w-auto", "w-qr", "t-qr"]
ALL = STOCK + ALTERNATIVES


def task(
    key, case="coatLarge", threads=4, freq=1.0, degree=1, width=256, order="grid", storage="memory"
):
    assert width in (128, 192, 256, 361) or 1 <= width < 256
    return dict(
        key=key,
        case=case,
        threads=threads,
        freq=float(freq),
        degree=degree,
        width=width,
        order=order,
        storage=storage,
    )


def job(cell, variant, profile, label=None, **extra):
    m, path = variant.split("-")
    assert path in PATHS
    return dict(
        **cell,
        label=label or cell["key"] + "-" + variant,
        profile=profile,
        variant=variant,
        mode=FITS[m],
        path=path,
        rhs="off" if path.endswith("off") else "auto",
        **extra,
    )


def audit(cell, variants=ACTIVE, feed=None):
    assert len(set(variants)) == len(variants)
    items = [job(cell, v, "capture", feed=feed) for v in variants]
    name = cell["key"] + "-lu"
    store = cell["storage"]
    items.append(
        job(
            cell,
            "s-off",
            "lu",
            label=name,
            sources=[j["label"] for j in items],
            disk=store != "memory",
            separate=store in ("split", "mapped"),
            mapped=store == "mapped",
        )
    )
    return items


def save(name, jobs):
    PLANS.mkdir(exist_ok=True)
    assert len(set(j["label"] for j in jobs)) == len(jobs)
    file = PLANS / (name + ".json")
    if file.exists():
        assert read(file) == jobs
    else:
        dump(file, jobs)
    print(name, len(jobs))
    return jobs


def primary():
    return [task("main" + str(t), threads=t) for t in [4, 1]]


def run():
    save("01-control", [v for c in primary() for v in audit(c, STOCK)])


if __name__ == "__main__":
    run()
