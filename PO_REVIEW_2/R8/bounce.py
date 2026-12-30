"""Compare the pinned solver with the trial shallow-crease rule and F5."""
import csv
import importlib.util
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from joint import m, to_axis_frame, HERE
from ghost_backend.assembly.fields import radar_frame_basis
from corner import double, mesh, F, AZ, EL
import numpy as np


def trial():
    with TemporaryDirectory() as folder:
        p = Path(folder) / "mesh_estimate.py"
        p.write_text(Path(m.__file__).read_text())
        subprocess.run(["patch", "--batch", "--fuzz=0", "-p4", "-i", str(HERE / "trial.patch")],
                       cwd=folder, check=True)
        spec = importlib.util.spec_from_file_location("trial_normals", p)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


def radar(fields):
    x = fields[:, :, [0, 2, 2, 1]].reshape(len(fields), -1, 2, 2)
    return np.einsum("nai,nfab,nbi->nfi", BASIS, x, BASIS).reshape(len(AZ), len(EL), -1, 2)


DIRECTIONS, BASIS = radar_frame_basis(AZ, EL, 90.)


def measure(pitch, flip, solver, f5):
    start = time.perf_counter()
    t = mesh(pitch, flip)
    shape = solver.MeshShape(to_axis_frame(t))
    assert shape.open_part_count == 0 and shape.part_count == 1
    b = solver.MeshBody(shape, bounces=2)
    ed = b.edges_at(F)
    if f5:
        f5.install(b)
    both = b.fields(DIRECTIONS, F, workers=1, edges=ed)
    cost = time.perf_counter() - start
    forks = b._bounces.forks if f5 else 0
    extra = getattr(shape, "bounce_normals", np.empty(0)).nbytes
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    single = b.fields(DIRECTIONS, [F[0]], workers=1)
    b._bounces = None
    one = b.fields(DIRECTIONS, F, workers=1, edges=ed)
    return (len(t), radar(both), radar(both-one), radar(single), cost, forks, extra, peak)


def compute(archive):
    sys.path.insert(0, str(archive / "sweep"))
    import per_frequency
    patched = trial()
    with (HERE / "rays.csv").open("w", newline="") as ray, (HERE / "costs.csv").open("w", newline="") as cost:
        w = csv.writer(ray, lineterminator="\n")
        c = csv.writer(cost, lineterminator="\n")
        w.writerow(["solver", "n", "flip", "pol", "az_deg", "el_deg", "f_GHz", "real_m", "imag_m",
                    "double_real_m", "double_imag_m", "alone_3_real_m", "alone_3_imag_m"])
        c.writerow(["solver", "n", "flip", "seconds", "forks", "extra_normal_bytes", "cumulative_maxRSS_MiB"])
        for pitch, flip in [(1., False), (1., True), (.012, False), (.012, True)]:
            for label, solver, f5 in [("stock", m, None), ("stock_F5", m, per_frequency),
                                      ("patch", patched, None), ("patch_F5", patched, per_frequency)]:
                n, total, two, single, *meta = measure(pitch, flip, solver, f5)
                print(label, n, flip, *meta, flush=True)
                c.writerow([label, n, int(flip), *meta])
                for (a, e, i, j), val in np.ndenumerate(total):
                    u, v = two[a, e, i, j], single[a, e, 0, j]
                    w.writerow([label, n, int(flip), ("VV", "HH")[j], AZ[a], EL[e], F[i], val.real,
                                val.imag, u.real, u.imag, v.real if not i else "", v.imag if not i else ""])
                ray.flush()
                cost.flush()


def integrate():
    with (HERE / "double.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["strips_per_face", "pol", "az_deg", "el_deg", "f_GHz", "real_m", "imag_m"])
        for n in [4096, 16384]:
            for a in AZ:
                for e in EL:
                    for (i, j), z in np.ndenumerate(double(a, e, F, n)):
                        w.writerow([n, ("VV", "HH")[j], a, e, F[i], z.real, z.imag])


if __name__ == "__main__":
    integrate()
    compute(Path(sys.argv[1]).resolve())
