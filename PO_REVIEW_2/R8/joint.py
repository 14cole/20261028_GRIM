"""Repeat the two-box frequency-dependence check on the c7edff98 application."""
import csv
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MPLBACKEND="Agg")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.po.calculation.small_roundings import rungs_of
from GRIM_Backend.geometry.frames import to_axis_frame
from ghost_backend.execution import options


def box(start, stop, flip=False):
    c = np.indices((2, 2, 2)).reshape(3, -1).T
    q = c * (np.array(stop) - start) + start
    faces = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1],
                      [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    if flip:
        faces = np.roll(faces, 1, axis=1)
    return q[faces[:, [[0, 1, 2], [0, 2, 3]]]].reshape(-1, 3, 3)


def boxes(h, flip=False):
    return np.concatenate([box([-.2, 0, 0], [0, .11, .06]),
                           box([0, 0, 0], [.17, .11, .06 + h], flip)])


def find_edges(t, fs):
    """Watch the unmodified contact search at x=0 and z=height of the taller box."""
    shape = m.MeshShape(to_axis_frame(t))
    assert shape.open_part_count == 0
    body = m.MeshBody(shape, bounces=1)
    feet = body._joints._feet
    reached = []

    def record(points, *args):
        foot, gap = feet(points, *args)
        x, y, z = points[..., 1], points[..., 2], points[..., 0]
        mask = ((abs(x) < 1e-10) & (abs(z - t[..., 2].max()) < 1e-10)
                & (y > 0.001) & (y < 0.109))
        reached.extend(foot[mask].min(axis=1))
        return foot, gap

    with patch.object(body._joints, "_feet", record):
        edges = body.edges_at(fs)
    rung = rungs_of(m.C0 * 1e-9 / np.array(fs))[0]
    x, y, z = edges.middle[:, 1], edges.middle[:, 2], edges.middle[:, 0]
    mask = (abs(x) < 1e-10) & (abs(z - t[..., 2].max()) < 1e-10) & (abs(edges.along[:, 2]) > .9999)
    length = edges.length[mask] @ edges.share[mask]
    weight = edges.rungs[:, -1]
    return [shape.part_count, max(reached, default=np.nan) * 1e3,
            np.min(rung[weight > 0]) * 100, np.max(rung[weight > 0]) * 100,
            np.max(rung) * 100, length @ weight * 1e3, edges.low.height @ edges.low.share @ weight * 1e3]


def run(t, az, el, fs, bounces):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "step.stl"
        path.write_text("solid boxes\n" + "".join(
            "facet normal 0 0 0\nouter loop\n" +
            "".join("vertex %.17g %.17g %.17g\n" % tuple(p) for p in face) +
            "endloop\nendfacet\n" for face in t) + "endsolid boxes\n")
        with patch.object(options, "fresh_cpu_budget", return_value=1):
            result = m.estimate_body_from_mesh(
                path, units="m", output_grim=Path(tmp) / "result.grim", frequencies_ghz=fs,
                azimuths_deg=az, elevations_deg=[el], bounces=bounces)
        assert result["triangle_count"] == 24
        with np.load(result["output"]) as z:
            field = z["rcs_complex"] if "rcs_complex" in z else z["rcs_amp_real"] + 1j * z["rcs_amp_imag"]
            assert field.shape[:3] == (len(az), 1, len(fs)), field.shape
            return 10 * np.log10(4 * np.pi * abs(field[:, 0, -1, :2]) ** 2)


def tables():
    with (HERE / "threshold.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["height_mm", "f_GHz", "added_1GHz", "closed_parts", "joint_search_upper_mm",
                    "short_reach_mm", "long_reach_mm", "search_limit_mm",
                    "effective_seam_length_mm", "effective_lift_mm"])
        for f, middle in [(3.4, 8.835), (5., 6.25), (2.4, 12.5)]:
            for h in [0, *np.round(middle + np.arange(-.030, .031, .001), 3)]:
                for extra in [False, True]:
                    w.writerow([h, f, extra, *find_edges(boxes(h / 1000), [1., f] if extra else [f])])
    with (HERE / "joint.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["height_mm", "flip_right", "bounces", "f_GHz", "el_deg", "az_deg", "pol",
                    "alone_dBsm", "with_1GHz_dBsm", "difference_dB", "below_peak_dB"])
        az = np.arange(0., 360., 2.)
        for h, f, flip, bounces in [(8.835, 3.4, False, 1), (8.835, 3.4, True, 1),
                                    (8.835, 3.4, False, None), (8.830, 3.4, False, 1),
                                    (8.840, 3.4, False, 1), (6.25, 5., False, 1),
                                    (12.5, 2.4, False, 1)]:
            t = boxes(h / 1000, flip)
            a, b = [run(t, az, 40, fs, bounces) for fs in [[f], [1., f]]]
            print(h, f, flip, bounces, np.sum(abs(b-a) > 3, axis=0), abs(b-a).max(axis=0), flush=True)
            for (i, j), value in np.ndenumerate(a):
                w.writerow([h, int(flip), bounces or "auto", f, 40, az[i], ("VV", "HH")[j],
                            value, b[i, j], b[i, j] - value, a.max() - value])


def chart():
    import matplotlib.pyplot as plt
    data = np.genfromtxt(HERE / "joint.csv", names=True, dtype="f8,i4,U4,f8,f8,f8,U2,f8,f8,f8,f8", encoding="utf8", delimiter=",")
    fig, axs = plt.subplots(2, 2, figsize=(11, 5.7), sharex=True, sharey="row", layout="constrained")
    for col, pol in enumerate(("VV", "HH")):
        d = data[(data["pol"] == pol) & (data["height_mm"] == 8.835)
                 & (data["flip_right"] == 0) & (data["bounces"] == "1")]
        ax, diff = axs[:, col]
        ax.plot(d["az_deg"], d["alone_dBsm"], color="#125878", label="3.4 GHz alone")
        ax.plot(d["az_deg"], d["with_1GHz_dBsm"], color="#bb5814", ls="--", label="3.4 GHz with 1 GHz")
        ax.set_title(pol)
        diff.axhspan(-3, 3, color="#e2edee")
        diff.plot(d["az_deg"], d["difference_dB"], color="#93355a")
        diff.set_xticks(np.arange(0, 361, 60))
        diff.set_xlabel("Azimuth (degrees)")
        diff.set_xlim(0, 360)
        for a in (ax, diff):
            a.grid(alpha=.2)
    axs[0, 0].legend(fontsize=8)
    axs[0, 0].set_ylabel("Level (dBsm)")
    axs[1, 0].set_ylabel("Sweep minus alone (dB)")
    fig.suptitle("Two touching boxes, 8.835 mm step, elevation 40°, one bounce")
    fig.savefig(HERE / "joint.png", dpi=140)


if __name__ == "__main__":
    tables()
    chart()
