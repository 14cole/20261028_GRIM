"""mesh.py GHZ OUT.exo [per=12] [edges=2.5] [quarter=FILE.npz]: a test vehicle as a mesh for a solver that computes
on the triangles it is given, such as SENTRi.

The vehicle "canards": a round body 84 in long and 6 in across with a half sphere as its nose, four canards and four
tail fins with sharp front and rear edges. One closed skin, bare metal, normals outward, in inches, nose along +y and
up along +z. Sides of 1/per wavelength at GHZ, and 1/(per * edges) along the sharp edges. Two mirror planes: a quarter
is meshed by gmsh and mirrored, so that the same triangles can be solved here in quarters (``quarter``, in meters, with
the axis along z and up along x).

Needs gmsh: GMSH=folder, with LD_LIBRARY_PATH=folder/lib.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.environ["GMSH"])
import gmsh  # noqa: E402

INCH, C0 = 0.0254, 299792458.0
R, LONG = 3.0, 84.0                         # radius and length of the body
# root, tip, span, sweep of the front edge in degrees, where the root ends, thickness
CANARD, FIN = (5.0, 2.5, 4.0, 35.0, 66.0, 0.25), (11.0, 7.0, 8.0, 25.0, 1.0, 0.3)
NAMES = ("nose", "body", "canards", "fins", "base")


def sections(root, tip, span, sweep, back, thick):
    """The six corners (radius, across, along) of a fin's section inside the body and at its tip, as in cad.py."""
    full, k = R + span, math.tan(math.radians(sweep))
    front = lambda r: back + root - (r - R) * k  # noqa: E731
    last = front(full) - tip
    rear = lambda r: back + (r - R) / span * (last - back)  # noqa: E731
    found = []
    for r, share in ((0.6 * R, 1.0), (full, max(tip / root, 0.35))):
        a, b, h = front(r), rear(r), 0.5 * thick * share
        c = a - b
        found.append([(r, y, z) for z, y in ((a, 0), (a - c / 4, h), (b + c / 4, h), (b, 0), (b + c / 4, -h), (a - c / 4, -h))])
    return np.array(found)


def solid_of(corners, turned):
    """A fin as a solid; ``turned`` puts it along y instead of x."""
    g = gmsh.model.occ
    at = [[g.addPoint(*((-y, r, z) if turned else (r, y, z))) for r, y, z in ring] for ring in corners]
    rings = [[g.addLine(ring[i], ring[(i + 1) % 6]) for i in range(6)] for ring in at]
    out = [g.addLine(at[0][i], at[1][i]) for i in range(6)]
    faces = [g.addPlaneSurface([g.addCurveLoop(ring)]) for ring in rings]
    for i in range(6):                      # not quite flat, so two triangles each, as in cad.py
        j = (i + 1) % 6
        cross = g.addLine(at[0][i], at[1][j])
        faces += [g.addPlaneSurface([g.addCurveLoop(loop)]) for loop in
                  ([rings[0][i], out[j], -cross], [cross, -rings[1][i], -out[i]])]
    return 3, g.addVolume([g.addSurfaceLoop(faces)])


def sharp_lines(fins=(CANARD, FIN), rim=True, tips=False, every=0.02):
    """Points along every sharp edge in the quarter: front, rear and tip of the fins, and the rim of the base."""
    found = []
    for fin in fins:
        inner, outer = sections(*fin)
        for corner in () if tips else (0, 3):                   # front and rear edge, from the skin of the body on
            a, b = inner[corner], outer[corner]
            a = a + (R - a[0]) / (b[0] - a[0]) * (b - a)
            found.append((a, b))
        found += [(outer[i], outer[(i + 1) % 6]) for i in range(6)]
    points = []
    for a, b in found:
        n = max(2, int(np.linalg.norm(b - a) / every))
        r, y, z = (a + np.linspace(0, 1, n)[:, None] * (b - a)).T
        points += [np.stack([r, y, z], 1), np.stack([-y, r, z], 1)]
    turn = np.linspace(0, math.pi / 2, int(R * math.pi / 2 / every))
    points += [np.stack([R * np.cos(turn), R * np.sin(turn), 0 * turn], 1)] * rim
    return np.concatenate(points)


def quarter(size, fine):
    """(points, triangles, block of each triangle, volume of the exact solid): the quarter with x and y above 0."""
    from scipy.spatial import cKDTree

    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    g = gmsh.model.occ
    body = [(3, g.addCylinder(0, 0, 0, 0, 0, LONG - R, R)), (3, g.addSphere(0, 0, LONG - R, R))]
    fins = [solid_of(sections(*fin), turned) for fin in (CANARD, FIN) for turned in (False, True)]
    whole, _ = g.fuse(body[:1], body[1:] + fins)
    whole, _ = g.intersect(whole, [(3, g.addBox(0, 0, -1, 30, 30, LONG + 2))])
    g.synchronize()
    assert len(whole) == 1, whole
    # How long the sides are beside the sharp edges, and beside the narrow faces at the tips of the fins.
    wide = lambda fin: 2 * sections(*fin)[1][1][1]  # noqa: E731
    wanted = [(cKDTree(sharp_lines()), fine)]
    wanted += [(cKDTree(sharp_lines((fin,), False, True)), min(fine, 0.85 * wide(fin))) for fin in (CANARD, FIN)]
    field, grow = gmsh.model.mesh.field, []
    for lines, least in wanted:
        some = []
        for _, tag in gmsh.model.getEntities(1):
            low, high = (each[0] for each in gmsh.model.getParametrizationBounds(1, tag))
            points = np.array(gmsh.model.getValue(1, tag, np.linspace(low, high, 41))).reshape(-1, 3)
            if lines.query(points)[0].max() < 0.011:
                some.append(tag)
        near = field.add("Distance")
        field.setNumbers(near, "CurvesList", some)
        field.setNumber(near, "Sampling", 400)
        grow.append(field.add("Threshold"))
        for name, value in (("InField", near), ("SizeMin", least), ("SizeMax", size), ("DistMin", 0.5 * least),
                            ("DistMax", 2.0 * size)):
            field.setNumber(grow[-1], name, value)
    least = field.add("Min")
    field.setNumbers(least, "FieldsList", grow)
    field.setAsBackgroundMesh(least)
    for name, value in (("Mesh.MeshSizeExtendFromBoundary", 0), ("Mesh.MeshSizeFromPoints", 0), ("Mesh.MeshSizeFromCurvature", 0),
                        ("Mesh.Algorithm", 6), ("Mesh.Smoothing", 10)):
        gmsh.option.setNumber(name, value)
    gmsh.model.mesh.generate(2)
    tag, xyz, _ = gmsh.model.mesh.getNodes()
    xyz, at = xyz.reshape(-1, 3), np.zeros(int(tag.max()) + 1, int)
    at[tag.astype(int)] = np.arange(len(tag))
    faces, block = [], []
    for _, tag in gmsh.model.getEntities(2):
        kind, (low, high) = gmsh.model.getType(2, tag), np.reshape(gmsh.model.getBoundingBox(2, tag), (2, 3))
        if kind == "Plane" and (high[0] < 1e-3 or high[1] < 1e-3):
            continue                                            # lies in a mirror plane
        number = (0 if kind == "Sphere" else 1 if kind == "Cylinder" else 4 if high[2] < 1e-3 else 2 if low[2] > 50 else 3)
        found = gmsh.model.mesh.getElementsByType(2, tag)[1].reshape(-1, 3).astype(int)
        faces.append(at[found])
        block += [number] * len(found)
    mass = gmsh.model.occ.getMass(*whole[0])
    gmsh.finalize()
    used, faces = np.unique(np.concatenate(faces), return_inverse=True)
    points, faces = xyz[used], faces.reshape(-1, 3)
    points[np.abs(points) < 1e-7] = 0.0                         # right in the planes and on the base
    v = points[faces]                                           # outward
    middle, normal = v.mean(1), np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    return points, faces, np.array(block), middle, normal, mass


def outward(points, faces):
    """Turns all triangles the same way round, the first outward: along shared sides from one to the next."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import breadth_first_order

    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    low, high, owner = np.minimum(a, b), np.maximum(a, b), np.repeat(np.arange(len(faces)), 3)
    order = np.lexsort((high, low))
    same = (low[order][1:] == low[order][:-1]) & (high[order][1:] == high[order][:-1])
    one, two = order[:-1][same], order[1:][same]
    alike = (a[one] == a[two])                                  # both run the same way: one has to turn
    graph = coo_matrix((np.where(alike, 2, 1), (owner[one], owner[two])), (len(faces),) * 2).tocsr()
    graph = graph + graph.T
    seen, before = breadth_first_order(graph, 0, directed=False)
    assert len(seen) == len(faces), "more than one piece"
    turn = np.zeros(len(faces), bool)
    for each in seen[1:]:
        turn[each] = turn[before[each]] ^ (graph[each, before[each]] == 2)
    return np.where(turn[:, None], faces[:, ::-1], faces)


def write_exodus(path, points, faces, block, title):
    """As the Exodus library writes it, in the classic 64-bit offset form, with its usual names and tables."""
    from scipy.io import netcdf_file

    with netcdf_file(str(path), "w", version=2) as file:
        for name, value in (("api_version", np.float32(6.02)), ("version", np.float32(6.02)),
                            ("floating_point_word_size", np.int32(8)), ("file_size", np.int32(1)),
                            ("maximum_name_length", np.int32(32)), ("int64_status", np.int32(0)), ("title", title)):
            setattr(file, name, value)
        for name, size in (("time_step", None), ("len_string", 33), ("len_line", 81), ("four", 4), ("len_name", 33),
                           ("num_dim", 3), ("num_nodes", len(points)), ("num_elem", len(faces)), ("num_el_blk", len(NAMES))):
            file.createDimension(name, size)
        file.createVariable("time_whole", "d", ("time_step",))
        file.createVariable("eb_status", "i", ("num_el_blk",))[:] = 1
        ids = file.createVariable("eb_prop1", "i", ("num_el_blk",))
        ids[:] = np.arange(len(NAMES)) + 1
        ids.name = "ID"
        for axis, values in zip("xyz", points.T):
            file.createVariable(f"coord{axis}", "d", ("num_nodes",))[:] = values
        text = lambda some: np.array([list(each.ljust(33, "\0")) for each in some], "S1")  # noqa: E731
        file.createVariable("eb_names", "c", ("num_el_blk", "len_name"))[:] = text(NAMES)
        file.createVariable("coor_names", "c", ("num_dim", "len_name"))[:] = text("xyz")
        for k in range(len(NAMES)):
            some = faces[block == k] + 1
            sizes = f"num_el_in_blk{k + 1}", f"num_nod_per_el{k + 1}"
            for name, size in zip(sizes, some.shape):
                file.createDimension(name, size)
            connect = file.createVariable(f"connect{k + 1}", "i", sizes)
            connect[:] = some
            connect.elem_type = "TRISHELL3"                            # as Cubit calls them unless told otherwise


def main():
    ghz, out = float(sys.argv[1]), sys.argv[2]
    options = dict(each.split("=", 1) for each in sys.argv[3:])
    wave = C0 / ghz / 1e9 / INCH
    size = wave / float(options.get("per", 12))
    fine = size / float(options.get("edges", 2.5))
    points, faces, block, _, _, mass = quarter(size, fine)
    faces = outward(points, faces)
    v = points[faces]
    # The quarter is open at the planes: its flux through them is zero, as both go through the origin.
    if np.einsum("ij,ij->", v[:, 0], np.cross(v[:, 1], v[:, 2])) < 0:
        faces = faces[:, ::-1]
    if "quarter" in options:
        np.savez(options["quarter"], points=points * INCH, faces=faces, block=block)
    # mirrored at both planes, points in the planes only once
    all_points, all_faces = [], []
    for g in range(4):
        image = points * [-1 if g & 1 else 1, -1 if g & 2 else 1, 1]
        all_faces.append((faces[:, ::-1] if g in (1, 2) else faces) + g * len(points))
        all_points.append(image)
    _, first, number = np.unique(np.round(np.concatenate(all_points) + 0.0, 9), axis=0, return_index=True, return_inverse=True)
    points = np.concatenate(all_points)[first] + 0.0
    faces, block = number.ravel()[np.concatenate(all_faces)], np.tile(block, 4)
    points = points[:, [1, 2, 0]]                               # nose along y, up along z
    order = np.argsort(block, kind="stable")
    faces, block = faces[order], block[order]
    used, faces = np.unique(faces, return_inverse=True)
    points, faces = points[used], faces.reshape(-1, 3)

    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    way = set(zip(a.tolist(), b.tolist()))
    assert len(way) == len(a) and all((q, p) in way for p, q in way), "not closed, or not all the same way round"
    v = points[faces]
    volume = np.einsum("ij,ij->", v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6
    sides = np.linalg.norm(v - np.roll(v, 1, axis=1), axis=2)
    area = 0.5 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
    worst = np.degrees(np.arcsin(np.clip(2 * area / np.sort(sides, axis=1)[:, 1:].prod(1), 0, 1)))
    print(f"{len(faces):,} triangles, {len(points):,} nodes, {len(a) // 2:,} sides; closed, all outward")
    print("blocks " + ", ".join(f"{k + 1} {name} {np.sum(block == k):,}" for k, name in enumerate(NAMES)))
    print(f"volume {volume:.3f} in3, of the exact solid {4 * mass:.3f}; surface {area.sum():.1f} in2")
    print(f"sides at {ghz:g} GHz in wavelengths: longest 1/{wave / sides.max():.1f}, median 1/{wave / np.median(sides):.1f}, "
          f"shortest 1/{wave / sides.min():.0f} ({sides.min():.3f} in); smallest angle {worst.min():.1f} degrees, "
          f"{np.mean(worst < 20):.2%} below 20")
    poor = v[worst < 15].mean(1)
    print(f"below 15 degrees: {len(poor)}, of these within 0.3 in of a fin's tip face "
          f"{sum(np.any(np.abs(np.abs(poor[:, [0, 2]]) - (R + fin[2])) < 0.3, axis=1).sum() for fin in (CANARD, FIN))}")
    write_exodus(out, points, faces, block, f"Test vehicle with canards and tail fins, inches, up to {ghz:g} GHz")


if __name__ == "__main__":
    main()
