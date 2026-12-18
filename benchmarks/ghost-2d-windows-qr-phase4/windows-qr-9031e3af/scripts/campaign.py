"""Audit and timing plans. Every trial uses fresh native processes."""

from itertools import chain

from design import ACTIVE, ALTERNATIVES, BROAD, STOCK, audit, primary, save, task


def cells(batch):
    return list(chain.from_iterable(batch))


def ari(k, threads=4):
    return task(
        f"air{k}t{threads}",
        case=f"air{k}",
        threads=threads,
        freq=k,
        storage="mapped" if k >= 7 else "split" if k >= 5 else "memory",
    )


def make():
    # Mesh ladder on the identical PEC boundary. Add h refinements around 480.
    save(
        "02-mesh",
        cells(
            audit(task(f"mesh{n}", "coat" if n == 120 else f"coatN{n}"), ["w-off", "w-auto", "t-auto"])
            for n in [120, 160, 240, 320, 400, 440, 520, 600]
        ),
    )
    # Cross-check unmodified high-frequency behavior early.
    save(
        "03-foil-control",
        cells(audit(dict(ari(i), key=f"unpatched{i}"), ["s-auto", "s-off"]) for i in [9, 8, 10]),
    )
    # Runs in the disposable patch tree are kept distinct even when the switch is disabled.
    save(
        "04-switch",
        cells(audit(dict(c, key="switch" + str(c["threads"])), ALTERNATIVES) for c in primary()),
    )
    save(
        "05-coats",
        cells(
            audit(task(f"{case}{n}", case, threads=n), [*STOCK, "s-qr", "t-qr", "w-qr", "w-idle"])
            for case in ["coat", "coatHigh", "coatSkew", "coatMag", "coatIBC"]
            for n in (4, 1)
        ),
    )
    save(
        "06-width",
        cells(
            audit(
                task(f"w{w}t{n}", width=w, threads=n),
                ACTIVE,
                feed=f"main{n}-s-off" if w == 361 else None,
            )
            for w in (128, 192, 361)
            for n in (4, 1)
        ),
    )
    save(
        "07-orders",
        cells(
            audit(task(f"order{o}t{n}", order=o, threads=n), ACTIVE)
            for o in ["reverse", "stride", "rotate", "offset"]
            for n in (4, 1)
        ),
    )
    save(
        "08-materials",
        cells(
            audit(task(c + "t4", c), [*STOCK, "s-qr", "w-qr", "t-qr"])
            for c in ["coatOffset", "coatSkewHigh", "coatMixed"]
        ),
    )
    save(
        "09-degree",
        cells(
            audit(task(f"{case}P{p}", case, degree=p), [*STOCK, "s-qr", "w-qr", "t-qr"])
            for case in ("coat", "coatSkew", "coatHigh")
            for p in (2, 3)
        ),
    )
    save(
        "10-frequency",
        cells(
            audit(task(f"{case}f{round(freq * 1000)}", case, freq=freq), BROAD)
            for case in ("coatLarge", "coatSkewHigh")
            for freq in (0.62, 1.35, 2.0)
        ),
    )
    save(
        "11-body",
        cells(
            audit(task(c + "t4", c), ["s-off", "s-auto", "w-off", "w-auto", "s-qr", "w-qr", "w-idle"])
            for c in ["bodies600", "bodies100mm", "tilted60", "magnetic", "nested"]
        ),
    )
    save("12-foil9", audit(ari(9), ["s-auto", "s-idle", "s-qr", "w-off", "w-auto", "w-idle", "w-qr"]))
    save(
        "13-foil",
        cells(
            audit(ari(i), ["s-auto", "s-qr", "w-auto", "w-qr"]) for i in [1, 2, 3, 4, 5, 6, 7, 8, 10]
        ),
    )
    save("14-foil1t", audit(ari(9, 1), ["s-auto", "s-qr", "w-auto", "w-qr"]))


if __name__ == "__main__":
    make()
