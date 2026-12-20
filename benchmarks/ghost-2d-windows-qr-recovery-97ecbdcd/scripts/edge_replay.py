"""Isolate F046 at 295 degrees with repeats, historic draws and full-peak controls."""

from config import PHASE4, read
from design import PLANS, SEED, audit, case, save
from tables import read_table


def make():
    jobs = []
    src = next(r for r in read(PLANS / "09-plus.json") if r["label"] == "full046-Rw")
    priors = PHASE4 / "windows-qr-9031e3af" / "results"
    draws = {
        r["run"]: int(r["validation_seed"])
        for r in read_table("factors", priors)
        if r["run"].startswith("coatHighN88P3-w-")
    }
    assert len(draws) >= 3

    def spec(key, t, **kwargs):
        arg = case(key, src["case"], t, degree=src["degree"], **kwargs)
        assert arg["freq"] == src["freq"] and not arg["tiles"]
        return arg

    for n, k in enumerate(("qr", "auto"), 1):
        draw = draws["coatHighN88P3-w-" + k]
        jobs += audit(
            spec(f"prior46v{n}", 4, draws=[draw]),
            "w",
            arms="RQB" if n == 1 else "BQR",
            direct="w",
        )
    for t in (4, 1):
        for i, order in enumerate(
            ("RQB", "QBR", "RBQ") if t == 4 else ("BQR", "RQB", "QBR", "RBQ"),
            1 + (t == 4),
        ):
            jobs += audit(
                spec(f"rep46t{t}r{i}", t, seed=SEED),
                "w",
                arms=order,
                direct="w" if i == 2 else "",
            )
        for start, n in ((295, 1), (280, 32)):
            jobs += audit(
                spec(
                    f"edge46t{t}n{n}",
                    t,
                    start=start,
                    count=n,
                    width=256 if n == 1 else n,
                    seed=SEED,
                ),
                "w",
            )
    save("22-edge", jobs)


if __name__ == "__main__":
    make()
