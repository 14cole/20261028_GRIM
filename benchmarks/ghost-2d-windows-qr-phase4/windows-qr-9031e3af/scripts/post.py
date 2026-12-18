"""Create compact portable records. No timing observations are filtered here."""

import argparse
from collections import defaultdict

from columns import export
from config import (
    CANDIDATE,
    CONTROL,
    EVIDENCE,
    RAW,
    ROOT,
    check,
    dump,
    norm_sha,
    read,
    sha,
)
from extract import reduce_runs
from tables import OUT, write


def provenance():
    from ladder import prepare as prepare_ladder
    from prepare_lab import prepare

    prepare()
    prepare_ladder()
    from tiled import prepare as tile

    for source in ("lab", "ladder"):
        tile(source)
    for t in (CONTROL, CANDIDATE, EVIDENCE):
        check(t)
    spec = read(ROOT / "patch.json")
    assert sha(ROOT / spec["file"]) == spec["patch_sha256"]
    for p, v in spec["ignored_test"].items():
        assert norm_sha(CANDIDATE / p) == v


def compact(names, dest, partial=False):
    provenance()
    dest.mkdir(parents=True, exist_ok=True)
    tables = defaultdict(list)
    settings = {}
    inputs = {}
    source = {}
    labels = set()
    for name in names:
        plan = ROOT / "plans" / f"{name}.json"
        jobs = read(plan)
        assert not any(j["label"] in labels for j in jobs)
        labels.update(j["label"] for j in jobs)
        t, env = reduce_runs(jobs, partial=partial)
        if not t["runs"]:
            continue
        for key, v in env.items():
            assert settings.setdefault(key, v) == v
        print(name, len(t["runs"]), flush=True)
        for spec in t["runs"]:
            label = spec["run"]
            spec["block"] = name
            b = RAW / label
            sample = read(b / "input.json")
            ident = ":".join(str(spec[k]) for k in ("case", "freq", "degree", "order"))
            assert inputs.setdefault(ident, sample) == sample
            spec["input"] = ident
            done = read(b / "done.json")
            for f, v in done["inputs"].items():
                if f in ("observer.py", "cases.py") and v != norm_sha(ROOT / "scripts" / f):
                    assert spec["adapter"] in ("lab", "ladder", "tile_lab", "tile_ladder")
                    f = spec["adapter"] + "/" + f
                assert source.setdefault(f, v) == v
            if spec["profile"] == "lu":
                summary, parts = export(label, dest)
                tables["accuracy"].extend(summary)
                tables["sections"].extend(parts)
            files = (
                "done.json",
                "process.json",
                "exit.json",
                "input.json",
                "fields.npy",
                "meta.json",
                "native.json",
                "samples.csv",
                "worker.json",
                "options.json",
                "job.json",
                "err.txt",
                "out.txt",
            )
            tables["private_inventory"].append(dict(run=label, **{f: sha(b / f) for f in files}))
        if t.get("native"):
            write("native/" + name, t.pop("native"), dest, zipped=True)
        for key, rows in t.items():
            tables[key].extend(rows)
    if not partial:
        assert len(tables["runs"]) == len(labels)
        a = {v["run"] for v in tables["runs"] if v["profile"] == "capture"}
        b = {v["run"] for v in tables["accuracy"]}
        assert a == b and len(tables["accuracy"]) == 2 * len(a)
    dump(dest / "settings.json", settings)
    dump(dest / "inputs.json", inputs)
    dump(dest / "frozen.json", source)
    for sub in ("lab", "ladder", "tile_lab", "tile_ladder"):
        for file in ("cases.py", "observer.py"):
            if sub + "/" + file in source:
                adapter = dest / "adapters" / sub / file
                adapter.parent.mkdir(exist_ok=True, parents=True)
                adapter.write_bytes((RAW / sub / "scripts" / file).read_bytes())
                assert norm_sha(adapter) == source[sub + "/" + file]
    for table, data in tables.items():
        if data:
            write(
                table,
                data,
                dest,
                zipped=table
                in {
                    "private_inventory",
                    "stages",
                    "forecast_observations",
                    "plans",
                    "calls",
                    "qr",
                    "proposals",
                    "sheet_checks",
                },
            )
    print("Rows per table", {k: len(v) for k, v in tables.items()})
    return tables


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("blocks", nargs="*")
    p.add_argument("--partial", action="store_true", help="Only for progress inspection, below QR_RAW")
    args = p.parse_args()
    names = args.blocks or [v.stem for v in sorted((ROOT / "plans").glob("*.json"))]
    compact(names, RAW / "staging" if args.partial else OUT, args.partial)
