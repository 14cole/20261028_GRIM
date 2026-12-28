"""Build the example vehicle without the window, from the same files as in the Assembly tab.

Run it from the folder that holds GRIM_Backend:

    python GRIM_Backend/assembly/example/build_headless.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))        # the folder that holds GRIM_Backend

from GRIM_Backend.assembly.headless import Vehicle

# =============================== EDIT THESE ================================
BODY, MESH, UNITS = HERE / "rocket.grim", HERE / "rocket.stl", "inches"
PARTS_3D = [(HERE / "fastener.grim", HERE / "fastener.csv")]    # a copy at each point
LINES = [(HERE / "seam.grim", HERE / "seam.csv")]               # a 2-D response along each line
OUTPUT = HERE / "output" / "rocket_vehicle.grim"
# ===========================================================================


def main():
    vehicle = Vehicle(BODY, MESH, units=UNITS)
    for response, points in PARTS_3D:
        print(vehicle.add_3d_part(response, points))
    for response, points in LINES:
        print(vehicle.add_line(response, points, correct_slant=True))       # these seams are bare metal
    OUTPUT.parent.mkdir(exist_ok=True)
    built = vehicle.build(OUTPUT)
    print("The vehicle:    ", built.output_path)
    print("Its parts alone:", built.features_only_output_path)
    print("Opens in the tab:", OUTPUT.with_suffix(".assembly.json"))


if __name__ == "__main__":
    main()
