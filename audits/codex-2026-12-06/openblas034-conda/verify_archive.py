"""Re-score the original runner artifact, preserving the online workflow status."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import zipfile

from summarize import summarize_run


study = Path(__file__).resolve().parent
raw = study / "results" / "fields.zip"
expected = "dfd81cf965509a1d7dbc3bfdf9fda0f12d273e4fd35a96ae02aaed64b78c2b07"
if hashlib.sha256(raw.read_bytes()).hexdigest() != expected:
    raise ValueError("The runner artifact differs from the archived original")
with tempfile.TemporaryDirectory() as scratch:
    folder = Path(scratch)
    with zipfile.ZipFile(raw) as archive:
        for name in archive.namelist():
            if Path(name).name != name or ".." in name:
                raise ValueError(f"Unexpected artifact member {name!r}")
        archive.extractall(folder)
    dense = summarize_run(study, folder, "dense")
    fixed = summarize_run(study, folder, "fixed")
    job = json.loads((folder/"dense.json").read_text())
    assert job["budget"] == 13
    for result, count in ((dense, 11), (fixed, 1)):
        provider = result["scipy_zgetrf_provider"]
        assert (provider["architecture"], provider["version"], provider["num_threads"]) == ("Haswell", "0.3.34", 2)
        assert result["provider_sha256"] == "f1424288e9ac125331102c0150b66fbd244560987779552e0e97d5cfd9de572b"
        assert result["process"]["returncode"] == 0
        assert len(result["errors_per_field"]) == count and not result["missing_fields"]
        assert max(result["errors_per_field"].values()) <= 1e-10
    assert dense["lu_return_sizes"].count(23319) == 2
    assert dense["error"] == "MemoryError" and "34966 DOFs" in dense["message"] and "18.85 GiB" in dense["message"]
    # Effective capacity is min(requested grant, live machine capacity).
    cap = float(re.search(r"safe allocation limit is ([0-9.]+) GiB", dense["message"]).group(1))
    assert 0 < cap <= job["budget"]
    assert fixed["quality_gate"]["passed"]
    assert json.loads((folder/"fixed.json").read_text())["panel_count"] == 4228
    summary = json.loads((study/"results"/"summary.json").read_text())
    assert (dense, fixed) == (summary["dense"], summary["fixed"])
    print(f"Passed archived product checks: 11 intermediate fields; max error {max(dense['errors_per_field'].values()):.6g}")
    print(f"Published fixed TE error {fixed['errors_per_field']['fixed.npz']:.6g}; effective fine-mesh grant {cap:.2f} GiB")
