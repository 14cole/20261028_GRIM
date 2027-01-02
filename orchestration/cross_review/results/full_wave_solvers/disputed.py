"""The looks that Codex's fine meshes missed, against a finer reference of our own.

disputed.py FINE_FOLDER CODEX_RESULTS   (FINE_FOLDER holds mirrored.py's canards_3.npz, canards_all_1.5.npz, ...)
"""
import csv
import glob
import os
import sys

import numpy as np

fine, results = sys.argv[1:3]
theirs = np.load(os.path.join(results, "vehicle_fine.npz"))
name = {"canards_3": "canards-pec-3", "canards_all_1.5": "canards-all-1.5", "cruciform_1.5": "cruciform-pec-1.5",
        "cruciform_3": "cruciform-pec-3", "cruise_3": "cruise-pec-3"}


def db(f):
    return 20.0 * np.log10(np.abs(f)) + 10.0 * np.log10(4.0 * np.pi)


rows = [r for r in csv.DictReader(open(os.path.join(results, "vehicle_misses.csv"))) if r["test"].startswith("fine/")]
for path in sorted(glob.glob(os.path.join(fine, "*.npz"))):
    case = name[os.path.basename(path)[:-4]]
    z = np.load(path)
    ours, codex = z["F"], theirs["fine-" + case][:, :2]
    off = np.abs(codex - ours)
    a, b = db(codex), db(ours)
    missed = np.where(b >= -40.0, np.abs(a - b) > 3.0, a >= -40.0)
    print(f"{case}: {int(z['N'])} unknowns; Codex's fine mesh against it: {missed.sum()} of {missed.size} missed, "
          f"typical error {db(np.median(off)):.1f} dBsm, 95% {db(np.percentile(off, 95)):.1f}")
    for r in rows:
        if r["control"] == case:
            i, k = int(r["row"]), {"VV": 0, "HH": 1}[r["channel"]]
            print(f"   nose {r['from_nose_deg']:>3} el {r['el_deg']:>2} {r['channel']}: saved reference "
                  f"{float(r['control_dBsm']):.2f}, Codex {a[i, k]:.2f} (file {float(r['test_dBsm']):.2f}), "
                  f"finer reference {b[i, k]:.2f} -> {'still missed' if missed[i, k] else 'right'}")
