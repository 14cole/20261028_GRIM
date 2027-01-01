"""solve.py CHECKOUT GHZ MESH.exo OUT.npz [BLOCK=OHM|BLOCK=FILE.csv …] [po] [round_body]

A vehicle from a mesh with blocks (meters, nose toward +y) by the PO Solver tab's own path: Full wave, or PO with "po",
181 azimuths from nose to tail, elevations 0 to 30. A block takes an impedance in ohm, such as body=1.4+65j, or one of
the example files in GRIM_Backend/po/example; every other block is bare metal. The fields are written in the order of
the files in ../references, to compare with ../apart.py.
"""
import pathlib
import sys
import tempfile
import time

import numpy as np

tree = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]


def coating(folder, name):
    if name.endswith(".csv"):
        return str(tree / "GRIM_Backend/po/example" / name)
    z, path = complex(name), folder / ("skin_" + "".join(c if c.isalnum() else "_" for c in name) + ".csv")
    path.write_text("frequency_hz,resistance_ohm,reactance_ohm\n"
                    + "".join(f"{hertz:g},{z.real!r},{z.imag!r}\n" for hertz in (1e5, 1e12)))
    return str(path)


def main():
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    ghz, mesh, out = float(sys.argv[2]), sys.argv[3], sys.argv[4]
    skins = dict(each.split("=") for each in sys.argv[5:] if "=" in each)
    folder = pathlib.Path(tempfile.mkdtemp())
    begun = time.time()
    said = estimate_body_from_mesh(
        mesh, units="meters", output_grim=str(folder / "a.grim"), frequencies_ghz=[ghz],
        azimuths_deg=list(np.arange(-90.0, 91.0)), elevations_deg=[0.0, 10.0, 20.0, 30.0],
        block_coatings={block: coating(folder, skins[block]) if block in skins else None
                        for block in read_surface_blocks(mesh)[2]},
        full_wave="po" not in sys.argv, round_body="round_body" in sys.argv)
    spent = time.time() - begun
    root = np.asarray(RcsGrid.load(said["output"]).rcs)[::-1, :, 0, :2]
    np.savez(out, F=np.transpose(root, (1, 0, 2)).reshape(-1, 2) / np.sqrt(4 * np.pi), N=0)
    print(f"{pathlib.Path(mesh).name}, {'PO' if 'po' in sys.argv else 'Full wave'}, {ghz:g} GHz, {skins or 'bare'}: "
          f"{said['triangle_count']:,} triangles, {spent:.0f} s. {' '.join(said['warnings'])[:160]}", flush=True)


if __name__ == "__main__":
    main()
