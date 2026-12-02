"""Verify the experimental selector through real certified Automatic dispatch."""
import argparse
import json
import os
from pathlib import Path
import platform
import tempfile

import psutil
from bench import measured, fields_error
from multishape import make_geometry


def match(root, geo, area, certified):
    comparison = "certified" if certified else "fixed"
    extra = ("--frequency", "3", "--require-nonlocal", *(("--certified",) if certified else ()))
    records = {}
    for mode in ("automatic", "dense"):
        label = f"{comparison}-{mode}"
        temp_fields = measured(root, geo, label, mode, area, 2200 if certified else 1200, extra)
        if temp_fields is not None and temp_fields.exists():
            records[mode] = (temp_fields, json.loads(temp_fields.with_suffix(".json").read_text()))
    if len(records) < 2:
        print("DISPATCH_OUTCOME", comparison, "at least one method did not publish", flush=True)
        return False
    auto_file, auto = records["automatic"]
    ref_file, ref = records["dense"]
    assert auto["mode"] == "automatic" and ref["mode"] == "dense"
    errors = fields_error(auto_file, ref_file)
    print("FIELD_ERRORS", comparison+"-actual-automatic-vs-forced-dense", json.dumps(errors), flush=True)
    decision = dict(automatic_selected=auto["automatic"]["selected"], actual_backend=auto["backend"],
                    reference_backend=ref["backend"], identical_selected_mesh=auto["panels"]==ref["panels"],
                    published_panel_counts=[auto["panels"],ref["panels"]], actual_spool_bytes=auto["observed_residual_spool_bytes"],
                    discrete_gate=[auto["fixed_mesh_gate_passed"],ref["fixed_mesh_gate_passed"]],
                    published_mesh=[auto.get("published_mesh"),ref.get("published_mesh")])
    print("DISPATCH_OUTCOME", comparison, json.dumps(decision), flush=True)
    assert max(errors.values())<=1e-8 and decision["identical_selected_mesh"]
    assert ref["backend"]=="cpu" and not ref["observed_residual_spool_bytes"]
    return auto["automatic"]["selected"]=="dense" and auto["backend"]=="cpu" and not auto["observed_residual_spool_bytes"]


def main():
    parser=argparse.ArgumentParser()
    for name in ("root","public"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--workflow", choices=("certified", "fixed"), required=True)
    parser.add_argument("--shape", choices=("ring", "separated"), default="ring")
    a=parser.parse_args()
    print("HOST", json.dumps(dict(system=platform.platform(),physical=psutil.cpu_count(logical=False),
          logical=psutil.cpu_count(),total_ram_gib=psutil.virtual_memory().total/2**30)),flush=True)
    with tempfile.TemporaryDirectory(prefix="ghost-route-dispatch-",dir=os.environ.get("RUNNER_TEMP")) as tmp:
        area=Path(tmp)
        geo=area/"derived.geo"
        make_geometry(a.public,geo,a.shape)
        assert match(a.root,geo,area,a.workflow=="certified"), f"{a.workflow} job did not verify the Dense route"


if __name__=="__main__":
    main()
