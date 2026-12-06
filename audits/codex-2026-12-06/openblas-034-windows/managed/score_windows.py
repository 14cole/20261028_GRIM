"""Recompute managed Windows qualification figures from the three original evidence ZIPs."""
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

folder = Path(__file__).resolve().parent
reference = folder.parent/"reference"

def json_file(archive, name):
    return json.loads(archive.read(name))

def error(estimate, baseline):
    if estimate.shape != (180,) or estimate.shape != baseline.shape or not np.isfinite(estimate).all():
        raise ValueError("Invalid 180-angle complex fields")
    return float(np.max(np.abs(estimate-baseline))/np.max(np.abs(baseline)))

with ZipFile(folder/"results"/"funded.zip") as a:
    with np.load(io.BytesIO(a.read('stock.npz'))) as stock, np.load(io.BytesIO(a.read('candidate.npz'))) as can:
        funded = {k:error(can[k],stock[k]) for k in ('VV','HH')}
    scored = json_file(a,'field-comparison.json')['per_polarization_peak_normalized_field_difference']
    np.testing.assert_allclose(list(funded.values()),[scored[k] for k in funded], rtol=1e-12, atol=0)
    assert max(funded.values()) <= 1e-10
    host = json_file(a, 'machine.json')["Name"].strip()
    candidate = json_file(a,'candidate.json')
    stock_data = json_file(a,'stock.json')
    assert candidate["mesh_convergence_certified"] and stock_data["mesh_convergence_certified"]
    assert candidate["quality_gate_passed"] and stock_data["quality_gate_passed"]
    assert stock_data["panel_count"] == candidate["panel_count"]
    assert candidate["runtime"]["sha256"] == 'd0073463ce449d6bb4a3f720b1ebf8a858b49ca2e376271585a7f75f6a1795d8'
    summary = {"funded_host":host, "funded_field_difference":funded,
               "funded_panels":candidate["panel_count"], "funded_kernels":[stock_data["runtime"]["kernel"],candidate["runtime"]["kernel"]],
               "funded_process":{v:json_file(a,f"{v}.process.json") for v in ('stock','candidate')}}
with ZipFile(folder/"results"/"suite.zip") as a:
    end = a.read("suite.txt").decode().strip().splitlines()[-3:]
    if not end[-1] == "OK": raise RuntimeError(end)
    summary["suite"] = end[0]
    summary["suite_host"] = json_file(a, "machine.json")["Name"].strip()
with ZipFile(folder/"results"/"channel.zip") as a:
    proc = json_file(a,'channel.process.json')
    events = [json.loads(line) for line in a.read("channel.jsonl").splitlines()]
    runtime, = [r["runtime"] for r in events if r["event"]=="verified_library"]
    assert runtime["kernel"].lower()=="haswell" and runtime["threads"]==2 and runtime["sha256"] == candidate["runtime"]["sha256"]
    assert not any(r["event"]=="base_lu_begin" for r in events)
    stages = {}
    for path in sorted(reference.glob("dense.p*.npz")):
        if path.name not in a.namelist(): continue
        with np.load(path) as known, np.load(io.BytesIO(a.read(path.name))) as candidate_field:
            stages[path.stem] = error(candidate_field["field"],known["field"])
    assert len(stages)==9 and max(stages.values())<1e-9 and proc["returncode"]==1
    refusal=(folder/"results"/"channel-refusal.txt").read_text()
    assert "Dense disk residual workspace no longer fits the remaining solve RAM budget." in refusal
    summary.update({"channel_host":json_file(a,"machine.json")["Name"].strip(), "channel_stage_errors":stages,
                    "channel_process":proc, "reason":"Dense disk residual workspace admission refused before the target LU",
                    "channel_provider":runtime,"channel_target_lu_entries":0})
specified = folder/"results"/"specified.zip"
if specified.exists():
    with ZipFile(specified) as a:
        events = [json.loads(line) for line in a.read("specified.jsonl").splitlines()]
        provider, = [r["value"] for r in events if r["event"]=="provider"]
        assert provider["kernel"].lower()=="haswell" and provider["threads"]==2 and provider["sha256"]==candidate["runtime"]["sha256"]
        meshes=[r for r in events if r["event"]=="mesh"]
        entries=[r for r in events if r["event"]=="base_lu_begin"]
        returned=[r for r in events if r["event"]=="base_lu_return"]
        case={"process":json_file(a,"specified.process.json"),"provider":provider,
              "host":json_file(a,"machine.json")["Name"].strip(), "mesh_digests":[m["digest"] for m in meshes],
              "target_lu_entries":len(entries),"target_lu_returns":len(returned)}
        if "comparison.json" in a.namelist():
            compare=json_file(a,"comparison.json")
            with np.load(io.BytesIO(a.read("fields.npz"))) as fields:
                err = {}
                for label in ("TE","TM"):
                    with np.load(reference/f"dense.p1.dense.{label}.23319.npz") as known:
                        err[label]=error(fields[label],known["field"])
            assert len(entries)>=2 and len(returned)>=2 and case["process"]["returncode"]==0
            assert meshes and all(r["panels"]==23319 and r["digest"]=="878f141c41918e6bed97fc7220d6c6b977fa0bf020eb45970793e861e5ceb930" for r in meshes)
            assert max(err.values())<1e-9 and compare["quality_gate"]["passed"]
            case.update(errors=err,numerical_gate=compare["quality_gate"]["passed"],residual=compare["residual_norm_max"],
                        mesh_certification=compare["mesh_convergence_certified"])
        else:
            case["exceptions"]=[r for r in events if r["event"]=="raised"]
        summary["specified"]=case
(folder/"results"/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
