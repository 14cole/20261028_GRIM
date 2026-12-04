"""Field comparison, GHOST metric: max over 180 angles of |F - F_ref| / max|F_ref|, per polarization.
  python score.py <ref.npz> <test.npz> [...]"""
import sys
import numpy as np
ref = np.load(sys.argv[1])
for f in sys.argv[2:]:
    t = np.load(f); out = []
    for k in sorted(ref.files):
        if k in t.files and t[k].shape == ref[k].shape and np.iscomplexobj(ref[k]):
            out.append("%s %.2e%s" % (k, np.abs(t[k] - ref[k]).max() / np.abs(ref[k]).max(), " (bit-identical)" if np.array_equal(t[k], ref[k]) else ""))
    print(f, "vs", sys.argv[1], "|", " | ".join(out))
