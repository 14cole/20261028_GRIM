"""Independent closed-prism checks for the geometry reader. No scattering calculations."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import platform
import struct
import sys
from tempfile import TemporaryDirectory

import numpy as np
import scipy
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from GRIM_Backend.geometry.surface import TriangleSurface, read_surface_blocks

SEED = 811100
FORMATS = ("binary", "ascii", "indexed", "material")
TRIALS = ("initial", "mirror", "rotate", "scale", "other_diagonal")


def prism(rng, offset, irregular):
    """Prism between two congruent polygons, triangulated with two cap centers."""
    n = int(rng.integers(3, 13))
    radius, height = rng.uniform(.4, 1.5, 2)
    step = 2 * np.pi / n
    angles = np.arange(n) * step
    if irregular:
        angles += rng.uniform(-.15, .15, n) * step
    xy = np.column_stack([np.cos(angles), np.sin(angles)]) * radius
    if irregular:
        xy[:, 1] *= rng.uniform(.4, .9)
    # Exact polygon area and perimeter before any mesh is written.
    x, y = xy.T
    cap = .5 * (x @ np.roll(y, -1) - y @ np.roll(x, -1))
    perimeter = np.linalg.norm(xy - np.roll(xy, 1, axis=0), axis=1).sum()
    xy = np.vstack([xy, [0, 0]])
    vertices = np.concatenate([np.column_stack([xy, np.full(n + 1, z)])
                               for z in (-height / 2, height / 2)])
    vertices[:, 0] += offset
    sides = n + 1
    sets = []
    for flip in (False, True):
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.extend([(n, j, i), (n + sides, i + sides, j + sides)])
            a, b, c, d = i, j, j + sides, i + sides
            faces.extend([(a, b, d), (b, c, d)] if flip else [(a, b, c), (a, c, d)])
        sets.append(np.array(faces))
    return vertices, sets, cap * height, 2 * cap + perimeter * height


def xyz(v):
    return " ".join(format(c, ".17g") for c in v)


def encode(fmt, vertices, faces, blocks):
    """Write independent fixtures in memory. Plain STL and indexed FAC have one block."""
    tri = vertices[faces]
    if fmt in ("binary", "ascii"):
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        normals /= np.linalg.norm(normals, axis=1)[:, None]
        if fmt == "binary":
            return b"R11".ljust(80, b" ") + struct.pack("<I", len(tri)) + b"".join(
                struct.pack("<12fH", *no, *t.flat, 0) for no, t in zip(normals, tri))
        lines = ["solid sample"]
        for no, t in zip(normals, tri):
            lines.extend(["facet normal " + xyz(no), "outer loop"])
            lines.extend("vertex " + xyz(p) for p in t)
            lines.extend(["endloop", "endfacet"])
        lines.append("endsolid sample")
    elif fmt == "indexed":
        lines = [f"{len(vertices)} {len(faces)}"]
        lines.extend(f"{3*i+2} {xyz(v)}" for i, v in enumerate(vertices))
        lines.extend(f"{1000+i} {3*a+2} {3*b+2} {3*c+2}" for i, (a, b, c) in enumerate(faces))
    elif fmt == "material":
        lines = ["FACET FILE", "1", "prisms", "0", str(len(vertices))]
        lines.extend(map(xyz, vertices))
        lines.extend(["1", "all", f"{len(faces)} 3"])
        lines.extend(f"{a+1} {b+1} {c+1} {7+idx}" for (a, b, c), idx in zip(faces, blocks))
    return ("\n".join(lines) + "\n").encode("ascii")


def require(ok, problem):
    if not ok:
        raise AssertionError(problem)


def exercise(folder, case):
    rng = np.random.default_rng(SEED + case)
    fmt = FORMATS[case % 4]
    irregular = bool((case // 4) % 2)
    count = 1 + (case // 8) % 2
    parts = [prism(rng, 4 * k, irregular) for k in range(count)]
    verts = np.concatenate([p[0] for p in parts])
    offsets = np.cumsum([0] + [len(p[0]) for p in parts[:-1]])
    blocks = np.concatenate([np.full(len(p[1][0]), k) for k, p in enumerate(parts)])
    volumes = np.array([p[2] for p in parts])
    areas = np.array([p[3] for p in parts])
    rot = Rotation.from_rotvec(rng.normal(size=3)).as_matrix()
    scale = 10. ** rng.uniform(-3., 3.)
    suffix = dict(binary=".stl", ascii=".stl", indexed=".fac", material=".facet")[fmt]
    path = folder / ("reused" + suffix)
    # Reuse the same pathname so stale reads would be visible in the coordinates.
    n = sum(len(p[0]) // 2 - 1 for p in parts)
    row = dict(case=case, format=fmt, irregular=int(irregular), solids=count,
               triangles=4*n, scale=scale, area_error=0., volume_error=0.)
    for trial in TRIALS:
        factor = scale if trial == "scale" else 1.
        vv = verts * factor
        if trial == "mirror":
            vv[:, 0] *= -1
        if trial == "rotate":
            vv = vv @ rot.T
        ff = np.concatenate([p[1][int(trial == "other_diagonal")] + start
                             for p, start in zip(parts, offsets)])
        payload = encode(fmt, vv, ff, blocks)
        path.write_bytes(payload)
        got, ids, names = read_surface_blocks(str(path))
        expected = vv[ff]
        if fmt == "binary":
            expected = expected.astype("<f4").astype(float)
        require(np.array_equal(got, expected), "coordinates/order")
        if fmt == "material":
            require(np.array_equal(ids, blocks), "block assignment")
            require(names == (("all",) if count == 1 else ("Material 7", "Material 8")), "material name")
        else:
            require(names == ("",) and np.array_equal(ids, np.zeros(len(ff))), "plain block")
        mesh = TriangleSurface(got)
        require(mesh.turned_count == (len(ff) if trial == "mirror" else 0), "orientation repair")
        report = mesh.topology_report
        require((report.welded_vertex_count, report.unique_edge_count, report.triangle_count) ==
                (2*n + 2*count, 6*n, 4*n), "V/E/F")
        require(report.watertight and report.consistently_wound and not report.duplicate_triangle_count,
                "closure or duplicates")
        require(report.connected_component_count == report.outward_closed_component_count == count,
                "signed components")
        measured = np.sort(report.signed_component_volumes_m3)
        vol_err = np.max(np.abs(measured / np.sort(volumes * factor**3) - 1))
        a, b, c = mesh.triangles.transpose(1, 0, 2)
        area_by_part = np.bincount(blocks, .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1))
        area_err = np.max(np.abs(area_by_part / (areas * factor**2) - 1))
        row["area_error"] = max(row["area_error"], float(area_err))
        row["volume_error"] = max(row["volume_error"], float(vol_err))
        tol = 1.e-5 if fmt == "binary" else 1.e-11
        require(max(vol_err, area_err) <= tol, f"{trial} metric error {vol_err} {area_err}")
        require(sha256(payload).digest() == sha256(path.read_bytes()).digest(), "file modified")
    return row


def controls(folder):
    head = "FACET FILE\n1\np\n0\n4\n0 0 0\n1 0 0\n0 1 0\n0 0 1\n1\ns\n2 3\n"
    valid = "1 2 3 7\n1 4 2 8\n"
    indexed = "3 1\n1 0 0 0\n2 1 0 0\n3 0 1 0\n"
    cases = {
        "good_reference.facet": head + valid,
        "fractional_index.facet": head + valid.replace("2 3", "2.9 3"),
        "fractional_material.facet": head + valid.replace("3 7", "3 7.9"),
        "merged_material.facet": head + valid.replace("2 8", "2 7.9"),
        "extra_row.facet": head + valid + "2 4 3 8\n",
        "missing_row.facet": head + "1 2 3 7\n",
        "unknown_index.facet": head + valid.replace("1 4", "1 5"),
        "fractional_index.fac": indexed + "1 1 2.9 3\n",
        "extra_row.fac": indexed + "1 1 2 3\n2 3 2 1\n",
        "nan.fac": indexed.replace("2 1 0 0", "2 nan 0 0") + "1 1 2 3\n",
        "degenerate.fac": indexed + "1 1 1 3\n",
        "empty.stl": bytes(84),
        "truncated.stl": bytes(80) + struct.pack("<I", 1) + bytes(49),
    }
    result = {}
    for name, data in cases.items():
        file = folder / name
        file.write_bytes(data if isinstance(data, bytes) else data.encode())
        try:
            tri, ids, labels = read_surface_blocks(str(file))
        except ValueError as exc:
            result[name] = {"reader_rejected": str(exc).replace(str(file), name)}
            continue
        details = dict(triangles=tri.tolist(), ids=ids.tolist(), labels=list(labels))
        try:
            TriangleSurface(tri)
            details["surface"] = "accepted"
        except ValueError as exc:
            details["surface"] = str(exc)
        result[name] = details
    return result


def main():
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        examples = controls(directory)
        rows, errors = [], {}
        for i in range(1000):
            try:
                rows.append(exercise(directory, i))
            except Exception as exc:
                errors[i] = f"{type(exc).__name__} {exc}".replace(temp, "scratch")
    report = dict(seed=SEED, trials=TRIALS, python=platform.python_version(),
                  numpy=np.__version__, scipy=scipy.__version__,
                  complete=len(rows), errors=errors, controls=examples)
    here = Path(__file__).resolve().parent
    (here / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if rows:
        with (here / "cases.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print(f"{len(rows)}/1000 completed all {len(TRIALS)} trials")
    if errors:
        raise RuntimeError(list(errors.items())[:5])


if __name__ == "__main__":
    main()
