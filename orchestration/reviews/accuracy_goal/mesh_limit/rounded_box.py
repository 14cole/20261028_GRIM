"""rounded_box.py CHECKOUT looks GHZ[,GHZ] [full]
rounded_box.py CHECKOUT number            environment GMSH, a folder with gmsh, and its lib folder in LD_LIBRARY_PATH

A box of 8 x 16 x 20 in whose four long edges are rounded with 0.1, 0.25 and 0.5 in.
looks: how far single looks from -40 dBsm up move when the edges are drawn sharp (0) or in 1 to 4 steps instead of 12, in
PO or in Full wave. number: up to which frequency the checkout calls the box fine enough when a mesher makes it by two rows of the
table, with the smallest size at the radius and at half of it.
"""
import math
import os
import pathlib
import sys

import numpy as np

IN, RADII = 0.0254, (0.1, 0.25, 0.5)


def outline(radius, steps):
    if not steps:
        return [(8, 4), (-8, 4), (-8, -4), (8, -4)]
    points = []
    for x, y, start in ((8, 4, 0), (-8, 4, 90), (-8, -4, 180), (8, -4, 270)):
        for step in range(steps + 1):
            turn = math.radians(start + 90 * step / steps)
            points.append((x - math.copysign(radius, x) + radius * math.cos(turn),
                           y - math.copysign(radius, y) + radius * math.sin(turn)))
    return points


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def looks(frequencies, full, some=(1, 2, 3, 4)):
    from GRIM_Backend.po.calculation import full_wave
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    from GRIM_Backend.tests.test_assembly_mesh import prism
    azimuth = np.radians(np.arange(0.0, 180.01, 1.0 if full else 0.5))
    ways = np.concatenate([np.stack([
        math.cos(up) * np.cos(azimuth), math.cos(up) * np.sin(azimuth), np.full(len(azimuth), math.sin(up))], axis=1)
        for up in np.radians((0.0, 20.0))])
    if full:
        some = (1, 2)
    for ghz in frequencies:
        for radius in RADII:
            found = {}
            for steps in (0, *some, 12):
                shape = MeshShape(np.asarray(prism(outline(radius, steps), -10, 10)) * IN)
                field = full_wave.solved_fields(shape, ways, [ghz])[0] if full else \
                    MeshBody(shape).fields(ways, [ghz], workers=2)
                found[steps] = level(np.asarray(field)[:, 0, :2])
            seen = found[12] > -40
            told = []
            for steps in (0, *some):
                moved = np.abs(found[steps] - found[12])[seen]
                told.append(f"{f'{steps} steps' if steps else 'sharp'} {100 * np.mean(moved < 1):.0f}% within 1 dB, most {moved.max():.1f} dB")
            print(f"{ghz:g} GHz, radius {radius} in ({radius * IN * ghz / 0.299792458:.2f} wavelengths), "
                  f"{'Full wave' if full else 'PO'}: " + "; ".join(told), flush=True)


def meshed(gmsh, radius, smallest, size, angle):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("box")
    cad = gmsh.model.occ
    box = cad.addBox(-8, 0, -4, 16, 20, 8)
    cad.synchronize()
    cad.fillet([box], [tag for _, tag in gmsh.model.getEntities(1) if abs(cad.getMass(1, tag) - 20) < 1e-6], [radius])
    cad.synchronize()
    for name, value in (("Max", size), ("Min", smallest), ("FromCurvature", 180 / angle)):
        gmsh.option.setNumber("Mesh.MeshSize" + name, value)
    gmsh.model.mesh.generate(2)
    tags, places, _ = gmsh.model.mesh.getNodes()
    at = np.zeros((int(tags.max()) + 1, 3))
    at[tags] = places.reshape(-1, 3)
    triangles = np.concatenate([np.asarray(nodes).reshape(-1, 3) for nodes in gmsh.model.mesh.getElements(2)[2]])
    gmsh.finalize()
    return at[triangles]


def number():
    sys.path.insert(0, os.environ["GMSH"])
    import gmsh
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    for ghz, size, angle in ((3, 1.25, 7), (10, 0.7, 4)):
        for radius in RADII:
            for smallest in (radius, radius / 2):
                mesh = meshed(gmsh, radius, smallest, size, angle)
                print(f"row of {ghz} GHz, radius {radius} in, smallest size {smallest:g} in: {len(mesh):,} triangles, "
                      f"good to {MeshShape(mesh * IN).coarse_above_ghz():.3g} GHz", flush=True)


if __name__ == "__main__":
    tree = pathlib.Path(sys.argv[1]).resolve()
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    if sys.argv[2] == "number":
        number()
    else:
        looks([float(each) for each in sys.argv[3].split(",")], "full" in sys.argv)
