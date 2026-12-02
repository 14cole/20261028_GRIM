"""Scale two public meshes without storing raw derived fixture or field arrays."""
import argparse
import json
import os
from pathlib import Path
import platform
import tempfile

import psutil

from bench import fields_error, measured


CASES = {"ring": ("480_ring.geo", 5, 54, 8), "separated": ("200_two_strips.geo", 50, 1300, 4)}


def make_geometry(source, destination, case):
    filename, old_count, new_count, named_segments = CASES[case]
    geometry = (source / filename).read_text()
    old = f"properties: 1 {old_count} 10 0 0"
    assert geometry.count(old) == named_segments
    assert geometry.count("50 3.2 -0.02 1 0") == 1
    geometry = geometry.replace(old, f"properties: 1 {new_count} 10 0 0")
    geometry = geometry.replace("50 3.2 -0.02 1 0", "50 3.2 -0.02 1.4 -0.08")
    destination.write_text(geometry)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("root", "public"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--case", choices=CASES, required=True)
    args = parser.parse_args()
    process = psutil.Process()
    print("HOST", json.dumps(dict(system=platform.platform(), physical=psutil.cpu_count(logical=False),
          logical=psutil.cpu_count(), affinity=process.cpu_affinity(), total_ram_gib=psutil.virtual_memory().total/2**30,
          available_gib=psutil.virtual_memory().available/2**30)), flush=True)
    with tempfile.TemporaryDirectory(prefix="ghost-independent-film-", dir=os.environ.get("RUNNER_TEMP")) as temp:
        area = Path(temp)
        geo = area / "temporary.geo"
        make_geometry(args.public, geo, args.case)
        extra = ("--frequency", "3", "--require-nonlocal")
        # Counterbalance run order across OSes; every individual method still runs fresh.
        modes = ("dense", "automatic") if os.name == "nt" else ("automatic", "dense")
        records = {}
        for mode in modes:
            path = measured(args.root, geo, mode, mode, area, 2500 if mode == "automatic" else 1050, extra)
            assert path is not None, f"{mode} exceeded the time limit"
            records[mode] = (path, json.loads(path.with_suffix(".json").read_text()))
        assert records["dense"][1]["backend"] == "cpu"
        auto_file, auto = records["automatic"]
        assert auto["automatic"]["selected"] == "compressed" and auto["backend"] == "cpu_compressed", auto["backend"]
        assert records["dense"][1]["panels"] == auto["panels"] and records["dense"][1]["solver_unknowns"] == auto["solver_unknowns"]
        errors = fields_error(auto_file, records["dense"][0])
        print("FIELD_ERRORS automatic-tile-to-same-host-dense", json.dumps(errors), flush=True)
        assert max(errors.values()) <= 1e-8, errors


if __name__ == "__main__":
    main()
