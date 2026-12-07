"""Compare candidate and baseline on the same Windows runner."""
import hashlib
from pathlib import Path
import sys

import numpy as np

candidate, baseline, result, reference = map(Path, sys.argv[1:])
def dlls(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (root / "tools").rglob("*.dll")}
binaries = dlls(candidate)
assert len(binaries) == 4 and binaries == dlls(baseline), binaries
print("Matched DLLs and SHA-256:", binaries, flush=True)
with np.load(result, allow_pickle=False) as a, np.load(reference, allow_pickle=False) as b:
    for key in ("frequencies", "azimuths"):
        np.testing.assert_array_equal(a[key], b[key])
    array, ref = a["rcs_complex"], b["rcs_complex"]
    error = np.max(np.abs(array - ref), axis=(0, 1, 2)) / np.max(np.abs(ref), axis=(0, 1, 2))
    print("Maximum complex-field differences / polarization peak:", error.tolist(), flush=True)
    assert np.all(error <= 1.e-12), error
