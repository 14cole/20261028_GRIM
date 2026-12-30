"""A thousand deterministic closed mock-ups for CAD and PO robustness checks."""
from concurrent.futures import ProcessPoolExecutor
import csv
import os
from pathlib import Path
import sys
import time
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", MPLBACKEND="Agg")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import numpy as np
from scipy.spatial.transform import Rotation
from GRIM_Backend.po.calculation import round_body as rb, mesh_estimate as m


def fixture(i):
    rng = np.random.default_rng(140081000+i)
    n = int(rng.choice([24, 32, 40, 48]))
    radius = rng.uniform(.033, .101)
    length = rng.uniform(11., 26.) * radius
    style = i % 4
    separate, irregular = style >= 2, bool(style % 2)
    nose = ("cone", "ogive", "rounded", "blunt")[i//4 % 4]
    family = ("four", "pair", "three", "two_sets", "fairing")[i//16 % 5]
    cnt = dict(four=4, pair=2, three=3, two_sets=4, fairing=4)[family]
    # Lateral angles are shifted and redistributed only on irregular meshes.
    angles = np.arange(n)*2*np.pi/n + rng.uniform(-.2, .2)
    if irregular:
        angles += rng.uniform(-.11, .11, n)*2*np.pi/n
    radials = np.column_stack([np.sin(angles), np.zeros(n), np.cos(angles)])
    s0, s1, s2, s3, s4 = (.04, .225, .36, .515, .68)
    y = [0, s0, s1, s2, s3, s4, .745]
    r = [1.]*len(y)
    for u in np.linspace(.2, 1, 5):
        y.append(.745 + .255*u)
        r.append({"cone":1-u, "ogive":1-u*u, "rounded":np.sqrt(1-u*u),
                  "blunt":1-.83*u}[nose])
    rings = np.array([radius*a*radials + [0, length*b, 0] for a, b in zip(r,y)])
    faces, tips = [], []
    def quad(q, flip=None):
        if flip is None:
            flip = irregular and rng.random() < .5
        faces.extend(q[[[0,1,2],[0,2,3]]] if not flip else q[[[1,2,3],[1,3,0]]])

    cuts = {}
    def add(count, j, span, shift, taper):
        start = int(rng.integers(n))
        for index in np.arange(count)*n/count:
            cuts[j, (round(index)+start)%n] = (span,shift,taper)
    add(cnt, 1, radius*rng.uniform(1.3,2.6)*(1.7 if family=="pair" else 1),
        length*rng.uniform(-.065,.005), rng.uniform(.5,.93))
    if family == "two_sets":
        add(4, 4, radius*rng.uniform(.85,1.45), -.012*length, .7)
    elif family == "fairing":
        add(1, 3, radius*.58, 0., .72)
    for k in range(n):
        col = [k, (k+1)%n]
        faces.append(np.array([[0,0,0], *rings[0,col[::-1]]]))
        for j in range(len(rings)-1):
            q = np.vstack([rings[j,col], rings[j+1,col[::-1]]])
            if r[j+1] == 0:
                faces.append(q[:3])
            elif (j,k) not in cuts:
                quad(q)
            else:
                span, shift, taper = cuts[j,k]
                axis = radials[col].sum(axis=0)
                offset = span*axis/np.linalg.norm(axis)
                outer = q + offset
                outer[:,1] += shift + (1-taper)*(q[:,1].mean()-q[:,1])
                if separate:
                    quad(q, False)
                    # Opposite hidden diagonal without changing the boundary.
                    quad(q[::-1], False)
                quad(outer)
                for a, b in zip(range(4), [1,2,3,0]):
                    quad(np.array([q[a], q[b], outer[b], outer[a]]))
                # Longitudinal tip edges meet adjacent planar faces at right angles.
                tips.extend([outer[[1,2]], outer[[3,0]]])
        if r[-1] > 0:
            faces.append(np.array([[0,length,0], *rings[-1,col]]))
    t = np.array(faces)
    if irregular:
        # Subdivide selected triangles strictly inside the old planar face.
        use = rng.random(len(t)) < .065
        centers = np.einsum("ij,ijk->ik",rng.dirichlet([2,2,2],use.sum()),t[use])
        t = np.concatenate([t[~use]] + [np.stack([t[use,j],t[use,(j+1)%3],centers],axis=1)
                                        for j in range(3)])
        rng.shuffle(t,axis=0)
    normal = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    assert np.all(np.linalg.norm(normal, axis=1) > 1e-14)
    assert (normal*t[:,0]).sum() > 0
    # Expose a different global pose, optionally with CAD-like binary32 rounding.
    rot = Rotation.random(random_state=rng).as_matrix() if i//80%2 else np.eye(3)
    move = rng.uniform(-2,2,3)*length if i//160%2 else np.zeros(3)
    binary = i//320%2
    meta = dict(case=i, family=family, nose=nose, sides=n, radius_m=radius, length_m=length,
                irregular=int(irregular), solids=1+len(cuts) if separate else 1, triangles=len(t),
                rotated=int(i//80%2), moved=int(i//160%2), binary32=binary)
    return t, np.array(tips), rot, move, meta


def inspect(i):
    t, tips, rot, move, info = fixture(i)
    p = t @ rot.T + move
    length, r = info["length_m"], info["radius_m"]
    if info["binary32"]:
        p = p.astype("f4").astype(float)
    info.update(parts="", open_parts="", tips=len(tips), missed_tip="", unexpected_smooth="",
                found="", axis_error_deg="", center_offset_over_r="", radius_error_pct="",
                span_error_pct="", exception="")
    try:
        shape = m.MeshShape(m.to_axis_frame(p))
        info.update(parts=shape.part_count, open_parts=shape.open_part_count)
        to_body = lambda a: (a[..., [1,2,0]] - move) @ rot
        edge = to_body(shape.edges)
        # Each selected tip edge is a single unsplit segment in the generator.
        left = np.max(abs(tips[:,None]-edge),axis=(2,3))
        right = np.max(abs(tips[:,None]-edge[:,::-1]),axis=(2,3))
        info["missed_tip"] = int((np.minimum(left,right).min(axis=1,initial=np.inf)>length*1e-6).sum())
        # Only smooth cylinder facets and their subdivisions have centers in this band.
        info["unexpected_smooth"] = int(((edge.mean(axis=1)[:,1] > .22501*length) &
                                         (edge.mean(axis=1)[:,1] < .35999*length)).sum())
        found = rb.find_round_body(shape.triangles)
        info["found"] = int(found is not None)
        if found is not None:
            axis = found.axis[[1,2,0]] @ rot
            angle = np.degrees(np.arccos(np.clip(abs(axis[1]), 0., 1.)))
            offset = np.linalg.norm(np.cross(to_body(found.foot),axis))
            info.update(axis_error_deg=angle, center_offset_over_r=offset/r,
                        radius_error_pct=100*(np.max(found.outline[:,0])/r-1),
                        span_error_pct=100*(np.ptp(found.outline[:,1])/length-1))
    except Exception as exc:
        info["exception"] = f"{type(exc).__name__} {exc}"
    return info


if __name__ == "__main__":
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool, (HERE/"shapes.csv").open("w",newline="") as fp:
        for i, row in enumerate(pool.map(inspect, range(1000))):
            if i == 0:
                out = csv.DictWriter(fp, fieldnames=list(row),lineterminator="\n")
                out.writeheader()
            out.writerow(row)
            if (i+1)%50 == 0:
                fp.flush()
                print(i+1, round(time.perf_counter()-t0,2), flush=True)
