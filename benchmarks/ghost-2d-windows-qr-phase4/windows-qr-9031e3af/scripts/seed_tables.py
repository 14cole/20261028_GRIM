"""Reduce recorded-sample diagnostics. Never include these pairs in ordinary medians."""

import argparse
from collections import defaultdict

import seed_sampling
from config import RAW, norm_sha, read, sha
from paired import run
from post import compact
from seed_sampling import BASE, DRAWS, PHASES, SECOND, TIMER
from tables import OUT, write

DEST = OUT / "replay"


def reduce(complete, late=False):
    keys = list(PHASES) if complete else list(PHASES[:1])
    if late or complete:
        keys.extend(("replay/late", "replay/more"))
    tables = compact(keys, DEST)
    signals, assemblies, samples, digests, links = [], [], [], [], []
    jobs = {r["run"]: r for r in tables["runs"]}
    configurations = defaultdict(list)
    for r in tables["factors"]:
        configurations[r["run"]].append(r)
    for key, v in jobs.items():
        raw = RAW / key
        v.update(angles=len(read(raw / "input.json")["angles"]))
        if v["profile"] == "lu":
            continue
        record = read(raw / "draw.json")
        assert record["driver"] == norm_sha(seed_sampling.__file__)
        j = read(raw / "done.json")["job"]
        assert record["given"] == [DRAWS[j["draw"]], SECOND][: len(record["given"])]
        assert len(record["given"]) == v["rebuilt"] + 1
        v.update(draw=j["draw"], initial=record["given"][0])
        sig = dict(
            run=key,
            driver=record["driver"],
            profile=v["profile"],
            draw=v["draw"],
            sha256=sha(raw / "draw.json"),
            seeds=record["given"],
        )
        digests.append(sig)
        end = sorted(configurations[key], key=lambda h: 0 if h["pol"] == "VV" else 1)
        assert [a["pol"] for a in end] == ["VV", "HH"]
        assert {a["validation_seed"] for a in end} == set(record["given"])
        if j["profile"] == "plain":
            assert not record["assembly"] and not record["checks"]
            assert v["same_field"]
            continue
        for x in record["assembly"]:
            sample = x.pop("rows")
            assemblies.append(dict(run=key, **x))
            for pos, idx in enumerate(sample):
                samples.append(dict(run=key, event=x["event"], position=pos, row=idx))
        for x in record["checks"]:
            signals.append(dict(run=key, **x))
        v.update(
            traced_coefficients=sum(x["coefficients"] for x in record["assembly"]),
            traced_queries=sum(x["queries"] for x in record["assembly"]),
        )
        if v.get("coefficients") is not None:
            assert v["traced_coefficients"] == v["coefficients"] and v["traced_queries"] == v["queries"]
        # Natural run, or, on another machine, the record with the same plan label.
        if j["variant"] == "w-auto" and j["key"] == "Rskew4":
            natural = TIMER if j["draw"] == "include" else BASE
            reference = read(RAW / natural / "done.json")
            assert read(RAW / natural / "input.json") == read(raw / "input.json")
            system = read(RAW / natural / "meta.json")["experimental_cpu"]["systems"]
            original = [t["compressed"]["validation_seed"] for t in system]
            links.append(
                dict(
                    run=key,
                    natural=natural,
                    original=original,
                    sample_match=list(dict.fromkeys(original)) == record["given"],
                    field_match=v["field"] == reference["field"],
                    coefficient_match=(
                        reference["solution"] == read(raw / "done.json")["solution"]
                        if reference["job"]["profile"] == "capture"
                        else None
                    ),
                )
            )
    write("runs", list(jobs.values()), DEST)
    for k, data in (
        ("traces", signals),
        ("assemblies", assemblies),
        ("draws", samples),
        ("digests", digests),
        ("sources", links),
    ):
        write(k, data, DEST)
    print("linked", links)
    if complete:
        run([v for v in jobs.values() if v["profile"] == "plain"], DEST)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--accuracy", action="store_true")
    args.add_argument("--late", action="store_true")
    options = args.parse_args()
    reduce(not options.accuracy, options.late)
