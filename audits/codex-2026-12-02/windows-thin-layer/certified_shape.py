"""Run both normal certified jobs and report a refusal even if the other method finishes."""
import argparse
import json
import os
from pathlib import Path
import platform
import tempfile

import psutil
from bench import fields_error, measured
from multishape import make_geometry


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--public", type=Path, required=True)
    p.add_argument("--shape", choices=("ring", "separated"), default="ring")
    a = p.parse_args()
    print("HOST", json.dumps(dict(system=platform.platform(),physical=psutil.cpu_count(logical=False),
          logical=psutil.cpu_count(), total_ram_gib=psutil.virtual_memory().total/2**30)), flush=True)
    with tempfile.TemporaryDirectory(prefix="ghost-certified-shape-", dir=os.environ.get("RUNNER_TEMP")) as tmp:
        area = Path(tmp)
        geo = area / "derived.geo"
        make_geometry(a.public, geo, a.shape)
        completed = {}
        for mode, cap in [("dense", 1600), ("automatic", 4200)]:
            field = measured(a.root, geo, mode, mode, area, cap, ("--frequency", "3", "--certified"))
            if field is not None and field.exists():
                completed[mode] = (field, json.loads(field.with_suffix(".json").read_text()))
        if len(completed) < 2:
            print("CERTIFIED_OUTCOME one or both jobs did not certify", flush=True)
            return
        errors = fields_error(completed["automatic"][0], completed["dense"][0])
        print("FIELD_ERRORS certified_automatic_vs_explicit_dense", json.dumps(errors), flush=True)
        a_meta = completed["automatic"][1]
        d_meta = completed["dense"][1]
        matches = (a_meta["panels"] == d_meta["panels"] and
                   a_meta["certification_by_polarization"] == d_meta["certification_by_polarization"])
        print("CERTIFIED_OUTCOME", json.dumps(dict(final_panels=[a_meta["panels"], d_meta["panels"]],
              actual_methods=[a_meta["backend"],d_meta["backend"]], same_panel_count=a_meta["panels"] == d_meta["panels"],
              identical_mesh_metrics=matches, within_comparison_limit=max(errors.values())<=1e-8)), flush=True)
        assert max(errors.values()) <= 1e-8


if __name__ == "__main__":
    main()
