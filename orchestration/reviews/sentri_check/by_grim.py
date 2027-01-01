"""by_grim.py CHECKOUT MESH.exo OUT.grim GHZ[,GHZ…]: GRIM's own "Full wave" of the test vehicle, through the same call as
the PO Solver tab: bare metal, inches, phi 0 to 360 in steps of 1 degree, elevations 0 and 20."""
import pathlib
import sys
import time

CHECKOUT = str(pathlib.Path(sys.argv[1]).resolve())
sys.path[:0] = [CHECKOUT, CHECKOUT + "/tools/GHOST"]


def main():
    import numpy as np
    from GRIM_Backend.po.calculation import mesh_estimate

    begun = time.time()
    done = mesh_estimate.estimate_body_from_mesh(
        sys.argv[2], units="inches", output_grim=sys.argv[3],
        frequencies_ghz=sorted(float(each) for each in sys.argv[4].split(",")),
        azimuths_deg=np.arange(0.0, 361.0), elevations_deg=[0.0, 20.0],
        block_coatings={name: None for name in ("nose", "body", "canards", "fins", "base")},
        full_wave="po" not in sys.argv[5:])
    print({key: value for key, value in done.items() if key != "output"}, f"{time.time() - begun:.0f} s")


if __name__ == "__main__":
    main()
