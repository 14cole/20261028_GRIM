"""Follow-up audits. Execute 16 and 17 with the separate input adapter."""

from campaign import cells
from design import audit, save, task


def make():
    save(
        "15-refinement",
        cells(
            audit(
                task(f"dense{n}", "coat" if n == 120 else f"coatN{n}"),
                ["w-qr", "t-qr"] + (["w-off"] if n > 600 else []),
            )
            for n in (160, 240, 320, 400, 440, 520, 600, 640, 720, 800, 960)
        ),
    )
    save(
        "16-transfer",
        cells(
            audit(task(f"{case}t4", case), ["s-off", "s-auto", "w-off", "w-auto", "s-qr", "w-qr"])
            for case in ["bodiesHigh", "bodiesLarge", "bridge60", "sheet40", "rotated80", "slabs4"]
        ),
    )
    save(
        "17-circle",
        cells(
            audit(
                task(f"{shape}N{n}", f"{shape}N{n}"),
                ["s-auto", "s-qr", "w-off", "w-auto", "w-qr", "t-qr"],
            )
            for shape in ("circle", "circleMag")
            for n in (64, 128, 256, 512, 1024)
        ),
    )
    save(
        "18-pstress",
        cells(
            audit(
                task(f"p{p}c{n}", "coatLarge" if n == 480 else f"coatN{n}", degree=p),
                ["s-auto", "w-off", "w-auto", "w-qr", "t-auto", "t-qr"],
            )
            for n, p in ((210, 2), (190, 3), (260, 2), (250, 3))
        ),
    )
    save(
        "19-contrast",
        cells(
            audit(
                task(f"cf{round(f * 1000)}{c}", c, freq=f),
                ["s-auto", "w-off", "w-auto", "w-qr", "t-auto", "t-qr"],
            )
            for f in (0.25, 3.0)
            for c in ("coatHigh", "coatMag", "coatSkew", "coatOffset")
        ),
    )


if __name__ == "__main__":
    make()
