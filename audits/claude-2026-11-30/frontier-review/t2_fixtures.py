"""Test 2 fixtures: separated conductor polygons (metres).  python t2_fixtures.py <dir> writes literal .geo files."""
import sys
import numpy as np

Q = np.array([(0, 0), (0.030, 0.004), (0.026, 0.022), (-0.004, 0.016)])
T = np.array([(0, 0), (0.034, -0.006), (0.012, 0.024)])
P = np.array([(0, 0), (0.022, -0.004), (0.032, 0.012), (0.014, 0.028), (-0.006, 0.014)])
B = np.array([(-0.025, -0.004), (0.025, -0.004), (0.025, 0.004), (-0.025, 0.004)])
OFF = [np.array(v) for v in ((0, 0), (0.060, 0.010), (0.020, 0.055), (0.085, 0.060), (-0.045, 0.040))]


def rot(poly, deg, centre=(0.0, 0.0)):
    a = np.deg2rad(deg); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return poly @ R.T + np.asarray(centre)


def cluster7():
    rng = np.random.default_rng(20261130); out = []
    for j in range(7):
        n = int(rng.integers(4, 7)); ang = np.sort(rng.uniform(0, 2 * np.pi, n)); rad = rng.uniform(0.008, 0.014, n)
        centre = np.array([0.045 * (j % 3), 0.045 * (j // 3)]) + rng.uniform(-0.004, 0.004, 2)
        out.append(centre + np.column_stack((rad * np.cos(ang), rad * np.sin(ang))))
    return out


def cases():
    r = float(np.hypot(0.025, 0.004)); d = 2 * r * 1.02; a = np.deg2rad(10)
    return {
        "rep3": [Q + OFF[0], Q + OFF[1], Q + OFF[2]],
        "uniq3": [Q + OFF[0], T + OFF[1], P + OFF[2]],
        "mix5": [Q + OFF[0], Q + OFF[1], T + OFF[2], P + OFF[3], Q + OFF[4]],
        "near": [rot(B, 25), rot(B, -35, (d * np.cos(a), d * np.sin(a)))],
        "overlap": [rot(B, 15), rot(B, 15, (0.006, 0.020))],
        "cluster7": cluster7(),
    }


def area(p):
    return 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))


def geo(polys, count=12):
    lines = ["Title: separated polygons"]
    for j, p in enumerate(polys):
        p = p if area(p) < 0 else p[::-1]                       # closed conductor loops are drawn clockwise
        lines += [f"Segment: body{j}", f"properties: 2 {count} 0 0 0"]
        lines += [" ".join(f"{v:.17g}" for v in (*a, *b)) for a, b in zip(p, np.roll(p, -1, 0))]
    return "\n".join(lines + ["IBCS_Resistances:", "", "Dielectrics:", ""]) + "\n"


def disks(polys):
    """bounding-box centre and enclosing radius per body (the same construction as Codex's shapes.decompose)"""
    out = []
    for p in polys:
        c = (p.min(0) + p.max(0)) / 2; out.append((c, float(np.max(np.linalg.norm(p - c, axis=1)))))
    return out


if __name__ == "__main__":
    for name, polys in cases().items():
        open(f"{sys.argv[1]}/{name}.geo", "w").write(geo(polys))
        dk = disks(polys); gaps = [np.linalg.norm(a[0] - b[0]) - a[1] - b[1] for i, a in enumerate(dk) for b in dk[:i]]
        print(name, len(polys), "bodies, smallest disk gap %.2f mm" % (1e3 * min(gaps)))
