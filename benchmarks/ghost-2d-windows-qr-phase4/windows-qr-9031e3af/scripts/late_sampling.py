"""Exercise actual rebuilds at other batch boundaries with the observed row draw.

No synthetic operator, forced residual or change in threshold. Every case also
has an independent direct control and a new same-mesh dense LU.
"""

import argparse
from unittest.mock import patch

import seed_sampling
from design import PLANS, audit, save, task

PHASE = "replay/late"
EXTRA = "replay/more"


def plan():
    cases = []
    (PLANS / "replay").mkdir(parents=True, exist_ok=True)
    primary = (
        (4, 128, "grid"),
        (4, 128, "reverse"),
        (1, 128, "grid"),
        (4, 64, "grid"),
        (4, 32, "grid"),
        (4, 128, "rotate"),
    )
    # At width 32 the observed trigger followed a capacity restart. Test
    # adjacent capacities long enough for the 129-degree direction to enter.
    extra = [(4, k, "grid") for k in (34, 36, 38, 40, 44, 48, 56, 96)]
    extra += [(4, k, o) for k, o in ((36, "offset"), (40, "reverse"))]
    for n, width, order in (*primary, *extra):
        key = f"L{order}{n}w{width}"
        for j in audit(
            task(key, "coatSkew", n, 1, 3, width=width, order=order), ["w-auto", "w-qr", "w-off"]
        ):
            if j["profile"] == "capture":
                j["draw"] = "include"
            cases.append(j)
    save(PHASE, cases[: 4 * len(primary)])
    save(EXTRA, cases[4 * len(primary) :])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--plan", action="store_true")
    args = p.parse_args()
    plan()
    if not args.plan:
        with patch.object(seed_sampling, "PHASES", (PHASE,)):
            seed_sampling.launch(0)
        with patch.object(seed_sampling, "PHASES", (EXTRA,)):
            seed_sampling.launch(0)
