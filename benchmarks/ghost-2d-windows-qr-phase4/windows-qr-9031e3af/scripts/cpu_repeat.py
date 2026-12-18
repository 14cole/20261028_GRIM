"""Repeat a single conditional contrast and retain context for both arms.

The launcher uses the original seeded worker unchanged. Only the run names and
the phase differ from the archived four pairs. No result is replaced.
"""

import csv
import hashlib
from statistics import median

from tables import OUT, read_table, write
from verify import ROOT, close, pair_checks, read, unique

SAMPLE = OUT / "replay"
FOLLOW = SAMPLE / "cpu"
PLANS = ROOT / "plans" / "replay"
SOURCE = "Rskew4-missQR"
PREFIX = "RCpu4-missQR"
CLOCKS = "wall_s cpu_s solver_s solver_cpu_s assembly_s factor_s angular_s peak_MiB peak_commit_MiB other_pct".split()


def repeat_plan():
    controls = read(PLANS / "conditional.json")
    group = [r for r in controls if r["group"] == SOURCE]
    assert len(group) == 8
    result = []
    for r in group:
        assert r["profile"] == "plain" and r["draw"] == "omit"
        j = dict(r, phase="cpu")
        for k in ("label", "pair", "group"):
            j[k] = j[k].replace(SOURCE, PREFIX)
        result.append(j)
    return result


def measure():
    from unittest.mock import patch

    import seed_sampling
    from config import RAW
    from design import save
    from paired import run
    from post import compact

    save("replay/cpu", repeat_plan())
    with patch.object(seed_sampling, "PHASES", ("replay/cpu",)):
        seed_sampling.launch(0)
    items = compact(["replay/cpu"], FOLLOW)
    run(items["runs"], FOLLOW)
    original = [r for r in read_table("runs", SAMPLE) if r["group"] == SOURCE]
    assert len(original) == 8
    samples = []
    digests = []
    for v in original + items["runs"]:
        name = v["run"]
        folder = RAW / name
        draw = read(folder / "draw.json")
        assert not draw["assembly"] and not draw["checks"] and len(draw["given"]) == 1
        digests.append(
            dict(
                run=name,
                driver=draw["driver"],
                seed=draw["given"][0],
                draw_sha=hashlib.sha256((folder / "draw.json").read_bytes()).hexdigest(),
            )
        )
        with (folder / "samples.csv").open(encoding="utf8", newline="") as fp:
            for sample in csv.DictReader(fp):
                samples.append(dict(run=name, **sample))
    write("draws", digests, FOLLOW)
    write("samples", samples, FOLLOW, True)
    verify_cpu(True)


def verify_cpu(emit=False):
    base = {v["run"]: v for v in read_table("runs", SAMPLE)}
    current = {v["run"]: v for v in read_table("runs", FOLLOW)}
    assert repeat_plan() == read(PLANS / "cpu.json")
    assert set(current) == {v["label"] for v in repeat_plan()}
    pair_checks(FOLLOW, current)
    driver = hashlib.sha256(
        (ROOT / "scripts" / "seed_sampling.py").read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    samples = {r["run"]: [] for r in read_table("draws", FOLLOW)}
    digests = unique("draws", "run", FOLLOW)
    for s in read_table("samples", FOLLOW):
        k = s["run"]
        if samples[k]:
            prev = samples[k][-1]
            assert float(s["offset_s"]) > float(prev["offset_s"])
            assert float(s["cpu_s"]) >= float(prev["cpu_s"])
        samples[k].append(s)
    rows = []
    for series, raw, group in (("original", base, SOURCE), ("repeat", current, PREFIX)):
        for side in ("A", "B"):
            cohort = [t for t in raw.values() if t["group"] == group and t["side"] == side]
            assert len(cohort) == 4
            for r in cohort:
                label = r["run"]
                src = base[r["capture"]]
                assert all(
                    src[k] == r[k]
                    for k in (
                        "snapshot",
                        "threads",
                        "variant",
                        "order",
                        "width",
                        "field",
                        "backend",
                        "support_qr_attempts",
                        "fallback_columns",
                        "rebuilt",
                        "max_rank",
                    )
                )
                assert r["same_field"] == "True" and float(r["observer_s"]) == 0
                assert digests[label,]["driver"] == driver and digests[label,]["seed"] == src["initial"]
                assert len(samples[label]) == int(r["samples"])
                out = dict(
                    series=series,
                    run=label,
                    side=side,
                    repeat=r["repeat"],
                    variant=r["variant"],
                    samples=len(samples[label]),
                    flat_s=r["flat_s"],
                    gap_s=r["max_sample_gap_s"],
                )
                for name in CLOCKS:
                    m = median(float(v[name]) for v in cohort)
                    x = float(r[name])
                    out.update(
                        {
                            name: x,
                            name + "_median": m,
                            name + "_delta": x - m,
                            name + "_pct": 100 * (x / m - 1) if m else "",
                        }
                    )
                rows.append(out)
    assert set(samples) == {r["run"] for r in rows}
    if emit:
        write("context", rows, FOLLOW)
    for x, y in zip(rows, read_table("context", FOLLOW), strict=True):
        for k, v in x.items():
            if isinstance(v, float):
                close(v, y[k])
            else:
                assert str(v) == y[k]
    print(
        "Checked both CPU cohorts, draws and", sum(len(v) for v in samples.values()), "counter samples"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    measure()
