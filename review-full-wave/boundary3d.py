"""Independent surface checks and off-diagonal reciprocity. No fitting samples reused."""

import csv
import sys

import numpy as np

from coupled import ex, fields, level, norm, operator, path, rhs
from fuselage import L, profile
from tail_trial import edge, fin_axes, half, lean, root, rt
from trial3d import archive, geometry, runs


def frame(p):
    radial = np.c_[0 * p, np.cos(p), np.sin(p)]
    return radial, np.cross(ex, radial)


def disk_checks(rng, n):
    radial, b = frame(rng.uniform(0, 2 * np.pi, n))
    for name, l, h in [("face", 0, 0.55), ("near rim", 0.570, 0.579)]:
        r = np.sqrt(rng.uniform(l * l, h * h, n))
        side = rng.choice([-1, 1], n)[:, None]
        yield name, np.c_[r[:, None] * radial + side * 0.09 * ex, side * radial, b]
    x = rng.uniform(-0.075, 0.075, n)
    yield "barrel", np.c_[x[:, None] * ex + 0.58 * radial, np.tile(-ex, (n, 1)), b]


def aircraft_checks(rng, n, fins):
    radial, b = frame(rng.uniform(0, 2 * np.pi, n))
    x = rng.uniform(0.02, L - 0.02, n)
    r, dr = profile(x)
    pos = x[:, None] * ex + r[:, None] * radial
    t = -norm(ex + dr[:, None] * radial)
    assert np.allclose(np.cross(t, b), norm(radial - dr[:, None] * ex))
    keep = np.ones(n, bool)
    if fins:
        for e, d in fin_axes():
            rr = pos @ e
            keep &= ~(
                (rr > 0)
                & (rr < rt)
                & (x >= edge(rr, 0))
                & (x <= edge(rr, 1))
                & (abs(pos @ d) < half)
            )
    yield "body", np.c_[pos, t, b][keep]
    if not fins:
        return
    broad = []
    walls = []
    for e, d in fin_axes():
        for sign in [-1, 1]:
            u = rng.uniform(0.12, 0.88, n // 8)
            y = rng.uniform(root(u, half) + 0.04, rt - 0.04)
            p = edge(y, u)[:, None] * ex + y[:, None] * e + sign * half * d
            broad.append(
                np.c_[p, np.tile(ex, (len(u), 1)), np.tile(sign * e, (len(u), 1))]
            )
            j = (sign + 1) / 2
            h = rng.uniform(-0.55, 0.55, n // 8) * half
            y = rng.uniform(root(j, h) + 0.04, rt - 0.04)
            p = edge(y, j)[:, None] * ex + y[:, None] * e + h[:, None] * d
            t = norm(ex * lean(j) + e)
            walls.append(
                np.c_[p, np.tile(t, (len(h), 1)), np.tile(sign * d, (len(h), 1))]
            )
    yield "fin faces", np.vstack(broad)
    yield "fin edge walls", np.vstack(walls)


def measure(name):
    _, _, s = geometry(name)
    run = np.load(archive(name))
    x = run["x"]
    f = fields()
    u = operator(f, s, True, nq=20) @ x
    diff = max(abs(level(np.diag(u)) - run["y"]))
    assert diff < 1.0e-3, (name, diff)
    rec = np.linalg.norm(u - u.T) / np.linalg.norm(u)
    rng = np.random.default_rng(107)
    n = 160
    it = (
        disk_checks(rng, n)
        if name.startswith(("disk", "fast"))
        else aircraft_checks(rng, n, not name.startswith("hull"))
    )
    rows = []
    for region, t in it:
        a = operator(t, s, nq=20)
        b = rhs(t, f)
        err = a @ x - b
        rms = np.linalg.norm(err) / np.linalg.norm(b)
        ratios = np.linalg.norm(err, axis=0) / np.linalg.norm(b, axis=0)
        row = (name, region, len(t), rms, ratios.max(), rec, diff)
        print(row, flush=True)
        rows.append(row)
    return rows


if __name__ == "__main__":
    with open(path / "boundary.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "case",
                "region",
                "held_out_points",
                "relative_boundary_residual",
                "worst_look_residual",
                "relative_reciprocity_error",
                "max_far_reeval_dB",
            ]
        )
        for label in sys.argv[1:] or runs:
            wr.writerows(measure(label))
            file.flush()
