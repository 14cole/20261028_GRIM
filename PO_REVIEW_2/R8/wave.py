"""Rebuild the prior Codex reference in a temporary directory. No GRIM imports."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
from corner import mesh, AZ, EL, F
import numpy as np

HERE = Path(__file__).resolve().parent


def solve(archive):
    with tempfile.TemporaryDirectory() as scratch:
        for fn in ("independent", "models", "cyclic", "combined", "mie_ref"):
            shutil.copy(archive / "maxwell" / (fn + ".py"), scratch)
        for src in ("kernel", "orbit", "magnetic"):
            subprocess.run(["g++", "-O3", "-std=c++17", "-shared", "-fPIC",
                            str(archive / "maxwell" / (src + ".cpp")), "-o", src + ".so"],
                           cwd=scratch, check=True)
        sys.path.insert(0, scratch)
        from combined import system
        with (HERE / "wave.csv").open("w", newline="") as fp:
            w = csv.writer(fp, lineterminator="\n")
            w.writerow(["triangles", "dof", "pol", "az_deg", "el_deg", "f_GHz", "method", "rcond",
                        "real_m", "imag_m", "level_dBsm"])
            for p in [.012, .009, .007]:
                t = mesh(p)
                for f in F:
                    z, diag = system(t, float(f), az=AZ, el=EL, weights=(.5, 1.), cond=True)
                    for (i, a, e, j), val in np.ndenumerate(z[..., :2]):
                        w.writerow([len(t), int(diag[i, 1]), ("VV", "HH")[j], AZ[a], EL[e], f,
                                    ("CFIE", "EFIE")[i], diag[i, 4], val.real, val.imag,
                                    10*np.log10(4*np.pi*abs(val)**2)])
                    fp.flush()


if __name__ == "__main__":
    solve(Path(sys.argv[1]).resolve())
