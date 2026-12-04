"""Rescore raw fields and process measurements; expects the audit trees created by fetch.py."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

sources = Path(sys.argv[1]) / "audits"
claude = sources / "claude-2026-12-04"
review = claude / "pr31-review" / "results"
baseline = claude / "certified-retry" / "results"
research = claude / "dense-reprice-check" / "results"
archive = sources / "codex-2026-12-04" / "certified-dense-recovery"

def read_json(path):
    return json.loads(path.read_text())

def fields(source, frequency=None):
    with np.load(source, allow_pickle=False) as arrays:
        selected = np.s_[:]
        if frequency is not None:
            # Multi-frequency jobs store the two sets in concatenated arrays.
            selected = arrays["freq"] == frequency
        result = {pol: arrays[pol][selected] for pol in ("TE", "TM")}
        for arr in result.values():
            assert arr.shape == (180,) and arr.dtype == np.complex128
            assert np.isfinite(arr).all()
        return result

def compare(ref, test):
    result = {}
    for pol, ref_data in ref.items():
        data = test[pol]
        err = np.abs(data - ref_data)
        denom = np.max(np.abs(ref_data))
        assert denom > 0.
        result[pol] = {
            "max_peak_relative": float(np.max(err) / denom),
            "bit_identical": data.tobytes() == ref_data.tobytes()
        }
    return result

def admission(run):
    steps = (run.get("adaptive") or {}).get("steps", [])
    return [s["dense_retry"]["status"] for s in steps if s.get("dense_retry")]

def measured(path):
    run = read_json(path)
    meter = read_json(path.with_name("m_" + path.name))
    return {"outcome": run["outcome"], "error": run.get("error"),
            "new_retry_records_in_published_steps": admission(run),
            "panels": run.get("panel_count"),
            "mesh_certified": run.get("mesh_convergence_certified"),
            "peak_GiB": meter["peak_tree_rss_gib"], "wall_s": meter["wall_seconds"],
            "original_disk_refusal_in_trace": "Dense disk residual workspace" in str(run.get("trace", "")),
            "original_disk_refusal_in_public_record": any("Dense disk residual workspace" in str(run.get(k, "")) for k in ("message", "diagnostics", "progress"))}

descriptor = read_json(archive / "ARCHIVE.json")
blob = (archive / "EVIDENCE.zip").read_bytes()
assert hashlib.sha256(blob).hexdigest() == descriptor["sha256"] and len(blob) == descriptor["bytes"]
out = {"evidence_sha256": descriptor["sha256"], "evidence_bytes": len(blob), "release": {}}
with ZipFile(io.BytesIO(blob)) as z:
    manifest = json.loads(z.read("FILE_MANIFEST.json"))
    assert len(manifest) == descriptor["members"]
    assert set(z.namelist()) == set(manifest) | {"FILE_MANIFEST.json"}
    for member, metadata in manifest.items():
        data = z.read(member)
        assert len(data) == metadata["bytes"] and hashlib.sha256(data).hexdigest() == metadata["sha256"]
    out["verified_evidence_members"] = len(manifest)
    for grant in ("4.00", "5.25"):
        prefix = "memory/release/release-" + grant + "/"
        samples = csv.DictReader(io.StringIO(gzip.decompress(z.read(prefix + "case.rss.csv.gz")).decode()))
        peak = max(int(row["tree"]) for row in samples)
        external = json.loads(z.read(prefix + "case.external.json"))
        assert peak == external["peak_tree_bytes"]
        run = json.loads(z.read(prefix + "case.json"))
        field_name = prefix + "case.npz"
        out["release"][grant] = {
            "members": sorted(n for n in z.namelist() if n.startswith(prefix)),
            "outcome": run["outcome"], "tree_peak_GiB": peak / 2**30, "wall_s": external["seconds"],
            "panels": run.get("panel_count"), "has_fields": field_name in manifest
        }
    codex_strip = fields(io.BytesIO(z.read("memory/release/release-5.25/case.npz")))
    codex_reference = fields(io.BytesIO(z.read("memory/harness/audits/codex-2026-12-04/dense-margin/reference.npz")))

claude_ref = fields(baseline / "strip382_13.npz")
claude_strip = fields(review / "strip382_525_prod.npz", 382.)
multi = review / "strip2f_6_prod.npz"
out["comparisons"] = dict(
    codex_5_25_vs_its_reference=compare(codex_reference, codex_strip),
    claude_5_25_vs_codex_5_25=compare(codex_strip, claude_strip),
    claude_5_25_vs_funded_baseline=compare(claude_ref, claude_strip),
    claude_5_25_vs_earlier_dense_reprice=compare(fields(research / "strip382_6_dense.npz"), claude_strip),
    claude_two_freq_382_vs_funded_baseline=compare(claude_ref, fields(multi, 382.)),
    claude_diel100_6=compare(fields(review / "diel100_6_stock.npz"), fields(review / "diel100_6_prod.npz")),
    claude_pent500_5_25_successes=compare(fields(review / "pent500_525_stock.npz"), fields(review / "pent500_525_prod_r2.npz")),
    claude_chev410_6=compare(fields(baseline / "chev410_6.npz"), fields(review / "chev410_6_prod.npz")),
    claude_pent500_13=compare(fields(baseline / "pent500_13.npz"), fields(review / "pent500_13_prod.npz"))
)
with np.load(multi, allow_pickle=False) as ar:
    freq, count = np.unique(ar["freq"], return_counts=True)
    out["multi_frequency_counts_per_polarization"] = dict(zip(map(str, freq.tolist()), count.tolist()))
out["claude_jobs"] = {
    p.stem[2:]: measured(p.with_name(p.name[2:])) for p in sorted(review.glob("m_*.json"))
}
print(json.dumps(out, indent=2, allow_nan=False))
