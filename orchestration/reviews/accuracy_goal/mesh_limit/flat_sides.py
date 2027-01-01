"""flat_sides.py CHECKOUT            environment GMSH, a folder with gmsh, and its lib folder in LD_LIBRARY_PATH

Up to which frequency a checkout calls bodies fine enough that really have flat sides: bars of 40 in over an outline and a
box of 8 x 16 x 20 in with chamfers, meshed more and more finely. The mesh has their shape exactly, so "any" is right. The
first column draws each face of a bar with two triangles, as a CAD export does: that could be a round body as well.
"""
import math
import os
import pathlib
import sys

import numpy as np

IN = 0.0254


def regular(sides, across):
    turn = 2 * np.pi * (np.arange(sides) + 0.5) / sides
    return list(zip(across / 2 * np.cos(turn), across / 2 * np.sin(turn)))


BARS = {
    "octagon 8 in across": regular(8, 8), "twelve sides 8 in across": regular(12, 8),
    "sixteen sides 20 in across": regular(16, 20),
    "chined body 16 x 6.5 in": [(8, 0), (5, 3), (2, 4.5), (-2, 4.5), (-5, 3), (-8, 0), (-5, -2), (5, -2)],
    "hexagon wing 12 in, bevels 14 deg": [(0, 0), (2, -0.5), (10, -0.5), (12, 0), (10, 0.5), (2, 0.5)],
    "double bevels of 25 and 10 deg": [(0, 0), (1, 0.466), (3, 0.82), (9, 0.82), (11, 0.466), (12, 0), (11, -0.466),
                                       (9, -0.82), (3, -0.82), (1, -0.466)]}


def triangles(gmsh, size):
    for name in ("Max", "Min"):
        gmsh.option.setNumber("Mesh.MeshSize" + name, size)
    gmsh.model.mesh.generate(2)
    tags, places, _ = gmsh.model.mesh.getNodes()
    at = np.zeros((int(tags.max()) + 1, 3))
    at[tags] = places.reshape(-1, 3)
    found = np.concatenate([np.asarray(nodes).reshape(-1, 3) for nodes in gmsh.model.mesh.getElements(2)[2]])
    return at[found]


def bar(gmsh, outline):
    cad = gmsh.model.occ
    points = [cad.addPoint(x, 0, z) for x, z in outline]
    lines = [cad.addLine(one, two) for one, two in zip(points, points[1:] + points[:1])]
    cad.extrude([(2, cad.addPlaneSurface([cad.addCurveLoop(lines)]))], 0, 40, 0)


def chamfered(gmsh, width):
    cad = gmsh.model.occ
    box = cad.addBox(-8, 0, -4, 16, 20, 8)
    cad.synchronize()
    edges = [tag for _, tag in gmsh.model.getEntities(1) if abs(cad.getMass(1, tag) - 20) < 1e-6]
    cad.chamfer([box], edges, [gmsh.model.getAdjacencies(1, edge)[0][0] for edge in edges], [width])


def main(tree):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), os.environ["GMSH"]]
    import gmsh
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    bodies = [(name, bar, outline, (40, 2, 1, 0.5)) for name, outline in BARS.items()]
    bodies += [(f"box with chamfers of {width} in", chamfered, width, (0.7, 0.35, 0.2)) for width in (0.25, 0.5, 1)]
    for name, draw, what, sizes in bodies:
        told = []
        for size in sizes:
            gmsh.initialize()
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.model.add("body")
            draw(gmsh, what)
            gmsh.model.occ.synchronize()
            mesh = triangles(gmsh, size)
            gmsh.finalize()
            limit = MeshShape(mesh * IN).coarse_above_ghz()
            told.append(f"{size} in {f'{limit:.3g} GHz' if math.isfinite(limit) else 'any'} ({len(mesh):,})")
        print(f"{name:36s}" + "; ".join(told), flush=True)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]).resolve())
