"""Short witnesses for one-row recovery with the two natural validation draws."""

import argparse
from unittest.mock import patch

import seed_sampling
from config import RAW, norm_sha, read
from design import PLANS, audit, save, task
from reduce_case import compact
from tables import OUT, write

PHASE = "replay/windows"
DEST = OUT / "replay" / "windows"


def plan():
    items = []
    for draw in ("omit", "include"):
        for start in (128, 129, 205):
            cell = task(f"S{draw}{start}", "coatSkew", 4, 1, 3, order=f"start{start}x1")
            for j in audit(cell, ["w-off"]):
                items.append(dict(j, draw=draw, parent="coatSkewP3"))
    for start, n, width in (
        (0, 31, 32),
        (0, 32, 32),
        (301, 32, 32),
        (0, 129, 34),
        (0, 130, 34),
        (0, 136, 34),
    ):
        cell = task(
            f"S{start}n{n}w{width}", "coatSkew", 4, 1, 3, width=width, order=f"start{start}x{n}"
        )
        for j in audit(cell, ["w-auto", "w-qr", "w-off"]):
            items.append(dict(j, draw="include", parent="coatSkewP3"))
    return save(PHASE, items)


def export(entries):
    compact([PLANS / (PHASE + ".json")], DEST)
    traces, meta = [], []
    for j in entries:
        if j["profile"] == "lu":
            continue
        name = j["label"]
        row = read(RAW / name / "draw.json")
        assert row["driver"] == norm_sha(seed_sampling.__file__)
        assert (
            row["given"] == [seed_sampling.DRAWS[j["draw"]], seed_sampling.SECOND][: len(row["given"])]
        )
        for x in row["checks"]:
            traces.append(dict(run=name, **x))
        for x in row["assembly"]:
            meta.append(dict(run=name, driver=row["driver"], **x))
    write("checks", traces, DEST)
    write("assembly", meta, DEST)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--plan", action="store_true")
    cli.add_argument("--export", action="store_true")
    args = cli.parse_args()
    jobs = plan()
    if not args.plan:
        if not args.export:
            with patch.object(seed_sampling, "PHASES", (PHASE,)):
                seed_sampling.launch(0)
        export(jobs)
