"""Preregister pairs. Randomize the order of cells, alternate sides within each cell."""

import random
from collections import defaultdict

from config import read
from design import PLANS, job, save
from reference_links import reference_for

SEED = 20261216
# A,B where positive changes indicate that B uses more resources.
CONTRASTS = {
    "default": ("s-auto", "w-qr"),
    "fitQR": ("s-qr", "w-qr"),
    "cost": ("t-qr", "w-qr"),
    "sQR": ("s-auto", "s-qr"),
    "tQR": ("t-auto", "t-qr"),
    "wQR": ("w-auto", "w-qr"),
    "disabled": ("w-auto", "w-idle"),
    "activate": ("w-idle", "w-qr"),
    "fitAuto": ("s-auto", "w-auto"),
    "costAuto": ("t-auto", "w-auto"),
    "fitOff": ("s-off", "w-off"),
    "costOff": ("t-off", "w-off"),
    "sRhs": ("s-off", "s-auto"),
    "tRhs": ("t-off", "t-qr"),
    "wRhs": ("w-off", "w-qr"),
    "extraTight": ("s-qr", "t-qr"),
}
CELL = "key case threads degree width storage order freq".split()


def catalog():
    entries = {}
    for path in sorted(PLANS.glob("*.json")):
        if not path.stem[:2].isdigit() or (
            int(path.stem[:2]) > 19
            and path.stem not in ("30-ordermain", "39-fine", "41-boundary", "43-airbudget")
        ):
            continue
        for j in read(path):
            if j["profile"] != "capture":
                continue
            assert j["label"] not in entries
            entries[j["label"]] = j
    return entries


def captures(key, contrast, entries):
    selected = []
    for variant in CONTRASTS[contrast]:
        alt = (
            key.replace("main", "switch")
            if key in ("main1", "main4") and variant.split("-")[1] not in ("off", "auto")
            else key
        )
        label = alt + "-" + variant
        j = entries[label]
        selected.append((j, label, reference_for(alt)))
    assert all(selected[0][0][k] == selected[1][0][k] for k in CELL if k != "key")
    return selected


def schedule(name, conditions):
    entries = catalog()
    rng = random.Random(SEED + int(name.split("-")[0]))
    out = []
    rounds = defaultdict(list)
    for key, contrast, count in conditions:
        assert count >= 4 and count % 2 == 0 and not any((key, contrast) in v for v in rounds.values())
        for repeat in range(1, count + 1):
            rounds[repeat].append((key, contrast))
    for repeat, order in rounds.items():
        rng.shuffle(order)
        for key, contrast in order:
            seq = "AB" if repeat % 2 else "BA"
            group = key + "-" + contrast
            pair = name[:2] + "-" + group + f"-r{repeat:02d}"
            source = captures(key, contrast, entries)
            for side in seq:
                j, capture, ref = source[int(side == "B")]
                cell = {k: j[k] for k in CELL}
                cell["key"] = key
                out.append(
                    job(
                        cell,
                        j["variant"],
                        "plain",
                        label="T" + pair + side,
                        capture=capture,
                        ref=ref,
                        group=group,
                        phase=name,
                        contrast=contrast,
                        pair=pair,
                        side=side,
                        repeat=repeat,
                        sequence=seq,
                    )
                )
    save(name, out)


def make():
    schedule(
        "20-principal",
        [
            (k, c, 8 if c in ("cost", "default", "wQR", "fitQR", "tQR", "sQR") else 4)
            for k in ("main1", "main4")
            for c in CONTRASTS
        ],
    )
    schedule(
        "21-coatings",
        [
            (f"{case}{n}", c, 4)
            for case in ["coat", "coatHigh", "coatSkew", "coatMag", "coatIBC"]
            for n in (1, 4)
            for c in ("default", "cost", "wQR", "fitQR")
        ],
    )
    schedule(
        "22-heldout",
        [
            (k, c, 4)
            for k in (
                "coatOffsett4",
                "coatSkewHight4",
                "coatMixedt4",
                "coatP3",
                "coatSkewP2",
                "coatHighP3",
            )
            for c in ("default", "cost", "wQR", "fitQR")
        ],
    )
    schedule(
        "23-full",
        [
            (k + "t4", c, 4)
            for k in ("bodies600", "bodies100mm", "tilted60", "magnetic", "nested")
            for c in ("default", "fitQR", "wQR")
        ],
    )
    schedule(
        "24-angles",
        [
            (k, c, 4)
            for k in ("w128t4", "w192t4", "orderoffsett4", "orderstridet4")
            for c in ("wQR", "tQR")
        ],
    )
    schedule(
        "25-nine", [(k, c, 4) for k in ("air9t4", "air9t1") for c in ("sQR", "wQR", "default", "fitQR")]
    )
    schedule("26-high", [(k, c, 4) for k in ("air8t4", "air10t4") for c in ("sQR", "wQR", "default")])
    schedule("27-low", [(f"air{i}t4", c, 4) for i in range(1, 8) for c in ("sQR", "default")])


if __name__ == "__main__":
    make()
