"""resonances.py CHECKOUT KIT [bodies=ball;plate_2_in_thick;…] [band=1.47,1.52] [step=0.25] [share=0]: fine sweeps.

A closed body has frequencies at which the electric field equation alone gives a false result. "Full wave" adds a
share of the magnetic one. Here a body is solved every STEP MHz over the BAND (GHz) on GRIM's own triangles, by its
own code. The true field changes slowly over so narrow a band, so what stands out of a smooth curve over frequency
(polynomial of degree 7 through complex fields) is false. ``share`` puts another share in place of GRIM's, 0 for the
electric equation alone. Looks: 91 azimuths at elevations 0 and 20, VV and HH.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, kit, option


def main():
    import numpy as np
    from bodies import ball_field, ball_mesh, odd_meshes
    from ghost_backend.assembly.fields import radar_frame_basis
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    if "share" in option:
        fw._SHARE = float(option["share"])
    low, high = (float(each) for each in option.get("band", "1.47,1.52").split(","))
    step = float(option.get("step", 0.25)) / 1e3
    bands = np.arange(low, high + step / 2, step)
    looks, _basis = radar_frame_basis(np.arange(-90.0, 91.0, 2.0), np.array([0.0, 20.0]), 90.0)
    meshes = dict(odd_meshes(), ball=ball_mesh(0.1, 4))
    for name in option.get("bodies", "ball;plate_2_in_thick;plate_half_inch_thick").split(";"):
        shape = MeshShape(to_axis_frame(meshes[name]))
        size, begun = fw.Size.of(shape), time.time()
        skin = fw.even(fw.skin_of(shape), size.side(high))
        field = []
        for ghz in bands:
            system = fw.System(skin, float(ghz), fw.threads_here())
            system.fill()
            system.factor()
            field.append(system.fields(looks)[:, :2])
        field = np.array(field)                                 # (frequency, look, polarization)
        at = (bands - bands.mean()) / np.ptp(bands) * 2
        basis = np.polynomial.chebyshev.chebvander(at, 7)
        flat = field.reshape(len(bands), -1)
        keep = np.ones(len(bands), bool)
        for _again in range(4):                                 # leave out the frequencies that stand out
            smooth = basis @ np.linalg.lstsq(basis[keep], flat[keep], rcond=None)[0]
            far = np.linalg.norm(flat - smooth, axis=1) / np.linalg.norm(smooth, axis=1)
            keep = far < max(3 * np.median(far), 1e-4)
        off = np.abs(db(flat) - db(smooth))
        level = db(smooth).reshape(field.shape)
        strong = (level > level.max(axis=(0, 1)) - 30).reshape(off.shape)
        worst = far.argmax()
        print(f"== {name}, {len(bands)} frequencies from {low:g} to {high:g} GHz, share {fw._SHARE:g}, {system.size:,} unknowns, "
              f"{time.time() - begun:.0f} s")
        print(f"   out of the smooth curve: median {np.median(far):.1e}, most {far.max():.1e} of the field, at {1e3 * bands[worst]:.2f} MHz; "
              f"looks more than 3 dB off at any frequency {100 * np.mean(off > 3):.3f}%, more than 1 dB {100 * np.mean(off > 1):.3f}%, most "
              f"{off.max():.1f} dB, within 30 dB of the peak {off[strong].max():.1f} dB; frequencies with a look more than 3 dB off "
              f"{int((off > 3).any(axis=1).sum())}", flush=True)
        if name == "ball":
            exact = np.array([ball_field(0.1, ghz) for ghz in bands])[:, None, None]
            print(f"   against the exact series: most {np.abs(db(field) - db(exact)).max():.3f} dB, phase up to "
                  f"{np.degrees(np.abs(np.angle(field / exact))).max():.2f} deg", flush=True)


if __name__ == "__main__":
    main()
