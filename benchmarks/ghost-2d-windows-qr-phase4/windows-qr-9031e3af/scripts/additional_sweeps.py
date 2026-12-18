"""Repeat the fixed-QR comparison and complete the two-budget airfoil experiment.

Use the existing per-process series driver without altering its observations.
A four-thread repeat is kept separate from the first four pairs.
"""

import argparse

from config import ROOT, dump, read
from sequence import plan, series
from timing import CONTRASTS


def terminal_reference():
    refs = {j["ref"] for j in read(ROOT / "plans" / "44-airtime.json") if j["key"] == "air10t1"}
    assert len(refs) == 1
    return refs.pop()


def extend(prefix, threads):
    assert (prefix, threads) in (("one", 1), ("follow", 4))
    whole = plan()
    assert whole == read(ROOT / "sequences" / "whole.json")
    template = [j for j in whole if j.get("contrast") == "fitQR"]
    jobs = []
    # Repeat the fixed-support fit contrast consecutively, then hold ordinary QR fixed.
    # The single-thread arm follows the original counterbalancing order first.
    main = whole if threads == 1 else template
    for prior in main + template:
        i = len(jobs)
        profile = prior["profile"]
        extra = {}
        if profile == "capture":
            variant = prior["variant"]
            name = prefix + "-" + variant
        else:
            c = prior["contrast"] if i < len(main) else "fitAuto"
            side = prior["side"]
            variant = CONTRASTS[c][int(side == "B")]
            group = prefix + "-" + c
            pair = group + "-" + str(prior["repeat"])
            name = pair + side
            extra = dict(
                pair=pair,
                contrast=c,
                sequence=prior["sequence"],
                side=side,
                repeat=prior["repeat"],
                phase=prefix,
                group=group,
                capture=("one" if threads == 1 else "whole") + "-" + variant,
                ref=terminal_reference() if threads == 1 else "air10t4-lu",
            )
        j = series(variant, profile, prior["frequencies"], name, **extra)
        j.update(key=prefix, threads=threads)
        assert j["frequencies"] == list(range(1, 11))
        for part in j["steps"]:
            part.update(key=f"air{int(part['freq'])}t{threads}", threads=threads)
        jobs.append(j)
    assert len({x["label"] for x in jobs}) == len(jobs) == (44 if threads == 1 else 16)
    return jobs


def qr_recheck():
    """Repeat both fixed-fit QR groups using their original order within each round."""
    jobs = []
    for j in plan():
        if j.get("contrast") not in {"sQR", "wQR"}:
            continue
        assert j["profile"] == "plain" and j["threads"] == 4
        for k in ("label", "phase", "group", "pair", "key"):
            j[k] = j[k].replace("whole", "recheck")
        for step in j["steps"]:
            step["label"] = step["label"].replace("whole", "recheck")
        assert j["capture"].startswith("whole-")
        jobs.append(j)
    assert len(jobs) == len({j["label"] for j in jobs}) == 16
    return jobs


def make(follow_only=False):
    for name, t in (("follow", 4), ("one", 1), ("recheck", 4)):
        if name != "follow" and follow_only:
            continue
        seq = qr_recheck() if name == "recheck" else extend(name, t)
        path = ROOT / "sequences" / (name + ".json")
        if path.exists():
            assert read(path) == seq
        else:
            dump(path, seq)
        print(name, t, "threads", len(seq), "processes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--follow-only", action="store_true")
    make(ap.parse_args().follow_only)
