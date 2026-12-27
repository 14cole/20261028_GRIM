"""Solve the example without the window, with a material for each block as in the PO Solver tab.

Run it from the folder that holds GRIM_Backend:

    python GRIM_Backend/po/example/solve_headless.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))        # the folder that holds GRIM_Backend

from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

# =============================== EDIT THESE ================================
MESH, UNITS = HERE / "rocket.exo", "inches"
MATERIALS = {                                   # every block of the mesh; None is bare metal
    "nose": HERE / "magnetic_100mil.csv",
    "body": None,
    "fins": HERE / "dielectric_100mil.csv",
}
FREQUENCIES_GHZ = [10.0]
AZIMUTHS_DEG = range(0, 360)
ELEVATIONS_DEG = [0.0]
OUTPUT = HERE / "output" / "rocket_coated.grim"
# ===========================================================================


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    solved = estimate_body_from_mesh(
        MESH, units=UNITS, block_coatings=MATERIALS, frequencies_ghz=FREQUENCIES_GHZ,
        azimuths_deg=AZIMUTHS_DEG, elevations_deg=ELEVATIONS_DEG, output_grim=OUTPUT)
    for warning in solved["warnings"]:
        print("Check:", warning)
    print("Solved:", solved["output"])


if __name__ == "__main__":
    main()
