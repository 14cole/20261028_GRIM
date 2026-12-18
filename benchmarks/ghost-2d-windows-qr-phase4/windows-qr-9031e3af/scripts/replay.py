"""Replay one declared cell and print its all-row and complex-field audit.

Use the reference run label, any captured run label or a cell key. Requires a
prepared study and the verified support patch. No product settings are changed.
"""

import argparse
import subprocess
import sys
from itertools import groupby

from columns import audit
from config import FIELD, RAW, ROOT, read
from extract import fields
from post import provenance
from reference_links import by_reference, declaration
from tables import write


def catalog():
    names = {}
    labels = {}
    for kind in ("plans", "subsets"):
        for path in sorted((ROOT / kind).glob("*.json")):
            for j in read(path):
                if j["profile"] == "plain":
                    continue
                label = j["label"]
                assert label not in labels
                labels[label] = (path, j)
                if j["profile"] == "lu":
                    assert j["key"] not in names
                    names[j["key"]] = label
    for k, v in declaration().items():
        assert k not in names
        names[k] = v["reference"]
    for label, (path, j) in labels.items():
        assert label not in names
        names[label] = names[j["key"]]
    return names, labels


def cli_runner(path, ref):
    plan = path.stem
    case = ref["case"]
    from tiled import adapter

    if adapter(ref).startswith("tile_"):
        source = RAW / adapter(ref)
    elif plan in ("11-body", "16-transfer", "17-circle", "smallerLab") or case.startswith("circle"):
        source = RAW / "lab"
    elif plan in ("33-coarsen", "smallerLadder") or case.startswith(("coatHighN", "coatSkewN")):
        source = RAW / "ladder"
    else:
        source = ROOT
    return [sys.executable, "-B", str(source / "scripts" / "runner.py"), str(path), "--jobs"]


def run(key, names, index, ready):
    label = names[key]
    path, ref = index[label]
    sources = ref["sources"]
    assert all(index[j][0] == path for j in sources)
    plan = [*sources, label, *by_reference(label)]
    if not ready:
        feeds = sorted({index[j][1]["feed"] for j in sources if index[j][1].get("feed")})
        for feed in feeds:
            first, source = index[feed]
            subprocess.run([*cli_runner(first, source), feed], check=True)
        # A single coarse study can span the original and tile-capable recorders.
        for command, jobs in groupby(plan, key=lambda n: cli_runner(*index[n])):
            subprocess.run([*command, *jobs], check=True)
    for name in plan:
        done = read(RAW / name / "done.json")
        assert done["exit"] == 0 and done["job"] == index[name][1]
        meta = read(RAW / name / "meta.json")
        assert meta["quality_gate"]["passed"] and meta["condition_est_computed"]
    stats, sections, cols, dense = audit(label)
    output = RAW / "replay" / ref["key"]
    base = ref.get("parent")
    if base and (RAW / (base + "-lu") / "done.json").exists():
        parent = fields(base + "-lu")
        for v in stats:
            p = ("VV", "HH").index(v["pol"])
            peak = max(abs(parent[:, p]))
            diff = abs(fields(v["run"])[:, p] - fields(label)[:, p]) / peak
            v.update(
                full_peak=peak,
                field_over_full_peak=max(diff),
                field_miss_full_peak=int(sum(diff > FIELD)),
            )
    print(f"{ref['key']} at {ref['freq']} GHz, P{ref['degree']}. Limits P and E 1e-12, F 1e-10.")
    print(
        "Run, polarization, columns, P/E/F misses, maxima P/E/F, union, F misses at full-sweep peak if available"
    )
    for r in stats:
        print(
            r["run"],
            r["pol"],
            r["columns"],
            "/".join(str(r[t + "_miss"]) for t in ("physical", "equilibrated", "field")),
            "/".join(f"{r[t]:.8g}" for t in ("physical", "equilibrated", "field")),
            r["any_miss"],
            r.get("field_miss_full_peak", "-"),
        )
    for name, values in (
        ("accuracy", stats),
        ("sections", sections),
        ("columns", cols),
        ("dense", dense),
    ):
        write(name, values, output, zipped=name in ("columns", "dense"))
    print("Exported below QR_RAW/replay/" + ref["key"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cells", nargs="*")
    p.add_argument(
        "--read-only",
        action="store_true",
        help="Do not start any solves. Only write the derived tables.",
    )
    p.add_argument("--list", action="store_true")
    args = p.parse_args()
    mapping, index = catalog()
    if args.list:
        for path, j in index.values():
            if j["profile"] == "lu":
                print(path.stem, j["key"], j["case"], j["order"], j["threads"], j["degree"], j["freq"])
    else:
        if not args.cells or any(key not in mapping for key in args.cells):
            p.error("Specify recorded names. See --list.")
        if not args.read_only:
            provenance()
        for name in dict.fromkeys(mapping[k] for k in args.cells):
            run(name, mapping, index, args.read_only)
