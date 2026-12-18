"""Test the documented replay command in a second, empty raw directory.

This validation reuses only the pinned, isolated source worktrees. It copies
the harness and inputs, with no results, arrays, worker caches or binary files.
Do not fold these repeats into the main totals or into timing estimates.
"""

import argparse
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from tables import OUT, read_table, write
from verify import GATES, ROOT, read, unique

SHORT = ("smallQR4", "onecoatSkewP3d205", "coatHighShort246")
PRIMARY = ("01-control", "02-mesh", "04-switch")
DEST = OUT / "replication"
FIXTURES = (
    "scripts",
    "plans",
    "sequences",
    "subsets",
    "coarse-probes.json",
    "boundary-probes.json",
    "snapshots.json",
    "requirements.txt",
    "patch.json",
    "support-9031e3af.patch",
)
BATCH = "index pol start n count mesh rhs solution retained_r solved_columns fallback_columns accepted_batches".split()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cases():
    primary = [
        v["key"]
        for name in PRIMARY
        for v in read(ROOT / "plans" / (name + ".json"))
        if v["profile"] == "lu"
    ]
    assert len(primary) == 12
    return primary + list(SHORT)


def source(key):
    return OUT / "subsets" if key in SHORT else OUT


def fresh():
    # Keep all writes outside both worktrees, under the study's private raw storage.
    raw = Path(os.environ["QR_RAW"]).resolve(strict=True)
    target = raw / "delivery-check"
    assert target.parent == raw
    return target / "study", target / "raw"


def execute():
    study, raw = fresh()
    assert not study.parent.exists(), "The delivery check requires a new private directory"
    study.mkdir(parents=True)
    raw.mkdir()
    for name in FIXTURES:
        item = ROOT / name
        if item.is_dir():
            shutil.copytree(item, study / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copyfile(item, study / name)
    assert not (study / "results").exists() and not any(raw.iterdir())
    env = dict(
        os.environ,
        QR_ROOT=str(study),
        QR_RAW=str(raw),
        FIT_RAW=str(raw),
        PHASE2_OUT=str(raw),
        PYTHONDONTWRITEBYTECODE="1",
    )
    env.pop("PYTHONPATH", None)
    with (raw / "replay.log").open("w", encoding="utf8") as log:
        subprocess.run(
            [sys.executable, "-B", str(study / "scripts" / "replay.py"), *cases()],
            env=env,
            cwd=study,
            check=True,
            stdout=log,
        )
    export()


def export():
    study, raw = fresh()
    records = []
    jobs = []
    blocks = []
    for key in cases():
        folder = raw / "replay" / key
        label = key + "-lu"
        names = []
        for table in ("columns", "dense"):
            samples = list(read_table(table, folder))
            assert samples
            if table == "columns":
                names = sorted({r["run"] for r in samples})
            payload = folder / (table + ".csv.gz")
            ref = source(key) / table / (label + ".csv.gz")
            original = gzip.decompress(ref.read_bytes())
            current = gzip.decompress(payload.read_bytes())
            records.append(
                dict(
                    key=key,
                    table=table,
                    count=len(samples),
                    identical=original == current,
                    reference=hashlib.sha256(original).hexdigest(),
                    repeated=hashlib.sha256(current).hexdigest(),
                )
            )
            if original != current:
                write("changed/" + label + "-" + table, samples, DEST, True)
        for name in [*names, label]:
            d = read(raw / name / "done.json")
            w = read(raw / name / "worker.json")
            assert d["exit"] == 0 and w["job"] == d["job"] and w["field_sha"] == d["field"]
            assert w["job"]["key"] == key
            for filename, sha in d["inputs"].items():
                path = (study / "scripts" if filename.endswith(".py") else study) / filename
                assert hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == sha
            meta = read(raw / name / "meta.json")
            assert meta["quality_gate"]["passed"] and meta["condition_est_computed"]
            initial = Path(os.environ["QR_RAW"]) / name
            earlier = read(initial / "done.json")
            assert earlier["job"] == d["job"] and earlier["inputs"] == d["inputs"]
            assert read(initial / "input.json") == read(raw / name / "input.json")
            sampling = {}
            if d["job"]["profile"] == "capture":
                for tag, record in (("prior", read(initial / "meta.json")), ("fresh", meta)):
                    seeds = [
                        s["compressed"]["validation_seed"]
                        for s in record["experimental_cpu"]["systems"]
                    ]
                    assert len(seeds) == 2
                    sampling.update({f"{tag}_{pol}": int(v) for pol, v in zip(("VV", "HH"), seeds)})
            jobs.append(
                dict(
                    key=key,
                    run=name,
                    profile=d["job"]["profile"],
                    revision=d["revision"],
                    utc=d["start"],
                    prior_end=earlier["end"],
                    prior_process=digest(initial / "done.json"),
                    **sampling,
                    field=d["field"],
                    snapshot=w["snapshot"],
                    input_sha=digest(raw / name / "input.json"),
                    result_sha=digest(raw / name / "worker.json"),
                    process_sha=digest(raw / name / "done.json"),
                    backend=w["backend"],
                    batches=len(w["batches"]),
                    wall_s=d["wall_s"],
                    cpu_s=d["cpu_s"],
                    peak_MiB=d["peak_MiB"],
                    peak_commit_MiB=d["peak_commit_MiB"],
                )
            )
            for b in w["batches"]:
                blocks.append(dict(key=key, run=name, **{k: b.get(k, "") for k in BATCH}))
    for key, items in (("tables", records), ("jobs", jobs), ("batches", blocks)):
        write(key, items, DEST)
    verify_delivery()


def verify_delivery():
    data = unique("tables", "key table", DEST)
    jobs = unique("jobs", "run", DEST)
    batches = unique("batches", "run index", DEST)
    seen = set()
    seen_batches = set()
    counts = defaultdict(int)
    assert set(data) == {(key, name) for key in cases() for name in ("columns", "dense")}
    for root in (OUT, OUT / "subsets"):
        original = unique("runs", "run", root)
        events = unique("batches", "run index", root)
        factors = unique("factors", "run pol", root)
        for key in cases():
            if source(key) != root:
                continue
            lu = key + "-lu"
            for name in ["columns", "dense"]:
                block = data[key, name]
                loc = name + "/" + lu
                ref = hashlib.sha256(
                    gzip.decompress((root / (loc + ".csv.gz")).read_bytes())
                ).hexdigest()
                assert (
                    ref == block["reference"] == block["repeated"] and block["identical"] == "True"
                ), (key, name)
                records = list(read_table(loc, root))
                assert int(block["count"]) == len(records)
                counts[name] += len(records)
                if name == "columns":
                    counts["miss"] += sum(
                        any(float(r[m]) > v for m, v in GATES.items()) for r in records
                    )
                    members = {r["run"] for r in records}
            for k in [*members, lu]:
                row = jobs[k,]
                main = original[k,]
                assert row["key"] == key and k not in seen
                assert row["revision"] == "9031e3af37857db4cd78c330b57722d0f03885a4"
                assert row["utc"] > row["prior_end"] == main.get("end", row["prior_end"])
                assert row["prior_process"] != row["process_sha"]
                assert all(row[n] == main[n] for n in ("profile", "backend", "field", "snapshot"))
                if k != lu:
                    changed = False
                    for pol in ("VV", "HH"):
                        old = row["prior_" + pol]
                        new = row["fresh_" + pol]
                        assert old == factors[k, pol]["validation_seed"] and 0 <= int(new) < 2**63
                        changed |= new != old
                    counts["changed_seeds"] += int(changed)
                seen.add(k)
                for i in range(int(row["batches"])):
                    tag = k, str(i)
                    o, p = events[tag], batches[tag]
                    assert p["key"] == key and all(o[n] == p[n] for n in BATCH), tag
                    seen_batches.add(tag)
    assert seen == {k for (k,) in jobs} and seen_batches == set(batches)
    print(
        "Fresh command check",
        len(seen),
        "processes,",
        len(seen_batches),
        "batch fingerprints,",
        dict(counts),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", action="store_true")
    mode.add_argument("--export", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.run:
        execute()
    elif args.export:
        export()
    else:
        verify_delivery()
