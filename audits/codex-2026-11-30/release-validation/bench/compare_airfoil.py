"""Compare exported fields to archived runs at matching physical angles."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("results", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parent
output = {}
for frequency, files in [(5, ["airfoil-auto5-360", "matched-5-compressed-1"]), (15, ["airfoil-auto15-180"])]:
    with np.load(args.results / f"airfoil{frequency}" / "airfoil.grim", allow_pickle=False) as z:
        field = z["rcs_complex"][:, 0, 0, :]
        labels = z["polarizations"].tolist()
        angles = z["azimuths"]
    for filename in files:
        path = root / "references" / (filename + ".npz")
        with np.load(path, allow_pickle=False) as z:
            a = z["incident_angles"] % 360
            idx = [np.flatnonzero(a == i % 360).item() for i in angles]
            ref = z["field"][idx, 0, 0, :]
            assert z["frequencies"].tolist() == [frequency]
        assert field.shape == ref.shape == (180, 2) and labels == ["VV", "HH"]
        rel = np.abs(field - ref) / np.max(np.abs(ref), axis=0)
        assert np.isfinite(rel).all()
        output[filename] = {"ref_npz_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                            "max_abs_error_divided_by_reference_channel_peak": dict(zip(labels, rel.max(axis=0))),
                            "worst_azimuth_deg": dict(zip(labels, angles[rel.argmax(axis=0)].tolist())),
                            "pass_regression_limit_1e-8": bool((rel.max(axis=0) <= 1e-8).all())}
print(json.dumps(output, indent=2))
assert all(r["pass_regression_limit_1e-8"] for r in output.values())
