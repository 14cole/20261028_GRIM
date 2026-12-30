"""F6 transformations on a large dihedral. F5 versus one-frequency calls."""
from pathlib import Path
import sys
import csv
from bounce import m, to_axis_frame, trial, mesh, HERE
import numpy as np


def compute(archive):
    sys.path[:0] = [str(archive / p) for p in ("integrity", "sweep")]
    import experiments as ex
    import per_frequency

    patched = trial()
    t = 20 * mesh(1.)
    a = np.array([20., 32.5, 45., 57.5, 70.])
    e = np.array([15.])
    fs = np.array([1., 5., 10.])
    db = lambda z: 10 * np.log10(4*np.pi*abs(z)**2)
    with (HERE / "moves.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["solver", "mode", "n", "forks", "pol", "original_az_deg", "original_el_deg", "f_GHz",
                    "base_dBsm", "test_dBsm", "change_dB", "base_depth_dB", "alone_dBsm", "sweep_minus_alone_dB"])
        for name, solver in [("stock", m), ("patch", patched)]:
            base = {}
            for mode in ["original", "turned", "moved", "random", "quarter", "fan", "compound", "diagonal"]:
                tri, U, d, R = ex.variant(t, a, e, mode)
                points, lines, basis, _, _ = ex.raw(tri, U, a, e, mode)
                shape = solver.MeshShape(points)
                assert shape.part_count == 1 and shape.open_part_count == 0
                b = solver.MeshBody(shape, bounces=2)

                def level(f):
                    z = b.fields(lines, f, workers=1)
                    field = z[:, :, [0, 2, 2, 1]].reshape(len(a), len(f), 2, 2)
                    return db(np.einsum("nai,nfab,nbi->nfi", basis, field, basis))

                single = np.concatenate([level([f]) for f in fs], axis=1)
                for masked in (False, True):
                    label = name + ("_F5" if masked else "")
                    if masked:
                        per_frequency.install(b)
                    values = level(fs)
                    forks = b._bounces.forks if masked else ""
                    if mode == "original":
                        base[label] = values
                    orig = base[label]
                    print(label, mode, forks, abs(values-single).max(), abs(values-orig).max(), flush=True)
                    for (i, j, k), val in np.ndenumerate(values):
                        ref = orig[i, j, k]
                        w.writerow([label, mode, len(tri), forks, ("VV", "HH")[k], a[i], e[0], fs[j],
                                    ref, val, val-ref, orig[:, j].max()-ref, single[i,j,k], val-single[i,j,k]])
                    fp.flush()


if __name__ == "__main__":
    compute(Path(sys.argv[1]).resolve())
