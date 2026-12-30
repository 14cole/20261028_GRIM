"""Control for the finite-piece subtraction assumption on simple PEC cylinders."""
import csv
import os
from pathlib import Path
import resource
import sys
import time

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "tools/GHOST"))
import numpy as np
from ghost_backend.bor.solver import solve_bor

AZ = np.arange(0, 181, 5)
POLS = ["VV", "HH"]
FREQ = (1, 3, 5, 10)
MESHES = (14, 28)
# Cylinder length, radius, outer contour of the collar in mm (radius, axial position).
SHAPES = {
    "square": (120, 20, [(20, 14), (26, 14), (26, -14), (20, -14)]),
    "taper": (160, 25, [(25, 22), (33, 15), (33, -2), (25, -9)]),
}
FRACTIONS = (1., .5, .75)


def profile(shape, attached, fraction, ghz, ppw):
    length, r, collar = SHAPES[shape]
    z = length * fraction / 2
    # Insert the same axial break points even for the smooth control.
    middle = collar if attached else [collar[0], collar[-1]]
    path = np.asarray([(0, z), (r, z), *middle, (r, -z), (0, -z)]) * .001
    n = np.ceil(np.linalg.norm(np.diff(path, axis=0), axis=1) * 14 * ghz / .299792458)
    assert ppw % 14 == 0
    count = n.astype(int) * (ppw // 14)
    return np.concatenate([np.linspace(a, b, m, endpoint=False)
                           for a, b, m in zip(path, path[1:], count)] + [path[-1:]])


def solve(shape, attached, fraction, ghz, ppw):
    points = profile(shape, attached, fraction, ghz, ppw)
    tic = time.perf_counter()
    result = solve_bor(points, 1e9 * ghz, AZ, formulation="cfie", workers=1)
    wall = time.perf_counter() - tic
    assert result["mode_converged"] and not result["warnings"], result["warnings"]
    # +x cylinder and xy-plane looks. The meridional polarization is global H.
    amp = np.array([result["amp_hh"], result["amp_vv"]]).T
    assert np.isfinite(amp).all()
    return amp, dict(shape=shape, attached=int(attached), fraction=fraction,
                     GHz=ghz, ppw=ppw, meridian_elements=len(points) - 1,
                     wall_s=wall, process_high_water_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
                     **{k:result[k] for k in ("n_unknowns", "modes_used", "mode_cap",
                         "mode_tasks_started", "mode_last_relative_increment", "max_cond",
                         "linear_residual", "linear_backward_error")})


def run():
    data = {}
    with (OUT / "resources.csv").open("w") as handle:
        writer = None
        for shape in SHAPES:
            for freq in FREQ:
                for ppw in MESHES:
                    for frac in FRACTIONS:
                        for attached in (False, True):
                            key = (shape, freq, ppw, frac, attached)
                            data[key], info = solve(shape, attached, frac, freq, ppw)
                            if writer is None:
                                writer = csv.DictWriter(handle, lineterminator="\n", fieldnames=info.keys())
                                writer.writeheader()
                            writer.writerow(info)
                            handle.flush()
                    print(shape, freq, ppw, round(info["wall_s"], 3), flush=True)
    with (OUT / "fields.csv").open("w") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow("shape GHz ppw fraction attached az_deg el_deg pol re_m im_m".split())
        for key, amps in data.items():
            for az, pair in zip(AZ, amps):
                for pol, amp in zip(POLS, pair):
                    writer.writerow([*key[:-1], int(key[-1]), az, 0, pol, amp.real, amp.imag])


if __name__ == "__main__":
    run()
