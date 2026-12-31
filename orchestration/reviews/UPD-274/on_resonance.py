"""on_resonance.py CHECKOUT KIT MESH[;MESH …] GHZ [most=3] [share=0.05] [folder=FOLDER]: "Full wave" right on a false resonance.

A closed body has frequencies at which the electric field equation alone gives a false result, in bands that can be
narrower than any sweep. They are found here on GRIM's own triangles, with its own matrix: near a frequency f the
eigenvalues w of Z^-1 dZ/df lie at 1/(f - f0), so f - 1/w are the zeros. On the MOST ones that change most looks the
body is solved with the electric equation alone and as GRIM solves it (with a share of the magnetic one), and both are
compared with the mean of the electric equation's results on both sides of the resonance.

MESH: a name of bodies.odd_meshes(), "ball", or cad_NAME (triangles in meters, nose at +z, in FOLDER).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, option                            # reads the arguments, too


def main():
    import numpy as np
    from scipy.linalg.lapack import cgetrs
    from scipy.sparse.linalg import LinearOperator, eigs
    from bodies import ball_mesh, odd_meshes
    from ghost_backend.assembly.fields import radar_frame_basis
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    ghz, usual = float(sys.argv[4]), float(option.get("share", fw._SHARE))
    turn = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    looks, _basis = radar_frame_basis(np.arange(-90.0, 91.0, 2.0), np.array([0.0, 10.0, 20.0, 30.0]), 90.0)
    known = dict(odd_meshes(), ball=ball_mesh(0.1, 4))
    for name in sys.argv[3].split(";"):
        begun = time.time()
        mesh = np.load(f"{option['folder']}/{name}.npy") @ turn if name.startswith("cad_") else known[name]
        shape = MeshShape(to_axis_frame(mesh))
        skin = fw.even(fw.skin_of(shape), fw.Size.of(shape).side(ghz))

        def filled(at, share):
            fw._SHARE = share
            system = fw.System(skin, at, fw.threads_here())
            system.fill()
            return system

        def solved(at, share):
            system = filled(at, share)
            system.factor()
            return system.fields(looks)[:, :2]

        slope = (filled(ghz + 5e-4, 0.0).matrix - filled(ghz - 5e-4, 0.0).matrix) / 1e-3
        system = filled(ghz, 0.0)
        count = system.size
        system.factor()

        def times(x):
            return cgetrs(system.factors, system.order, (slope @ x.astype(np.complex64))[:, None], trans=1)[0][:, 0].astype(complex)

        found = eigs(LinearOperator((count, count), times, dtype=complex), k=16, which="LM", tol=1e-5, return_eigenvectors=False)
        zeros = sorted((ghz - 1 / found).tolist(), key=lambda f: abs(f.real - ghz))
        # A real mode radiates and lies far from the axis; a false one lies almost on it.
        false = [f for f in zeros if abs(f.imag) < 1e-3 and abs(f.real - ghz) < 0.03]
        print(f"== {name}, {count:,} unknowns, {ghz:g} GHz: {len(false)} false resonances nearby: "
              + ", ".join(f"{1e3 * f.real:.2f}" for f in sorted(false, key=lambda f: f.real)) + f" MHz ({time.time() - begun:.0f} s)", flush=True)
        for start in false[:int(option.get("most", 3))]:
            at = start.real
            for _again in range(2):                             # nearer, by the same way from the place itself
                system = filled(at, 0.0)
                system.factor()
                near = at - 1 / eigs(LinearOperator((count, count), times, dtype=complex), k=1, which="LM", tol=1e-5, return_eigenvectors=False)[0]
                at = near.real
            half = max(abs(near.imag), 1e-7 * ghz)
            aside = [solved(at + sign * 60 * half, 0.0) for sign in (-1, 1)]
            right, plain, mixed = sum(aside) / 2, solved(at, 0.0), solved(at, usual)
            level = db(right) - db(right).max(axis=0)
            print(f"   {1e3 * at:.4f} MHz, half width {1e3 * half:.4f} MHz; the two sides differ by up to {np.abs(db(aside[0]) - db(aside[1])).max():.2f} dB")
            for label, field in (("electric equation alone", plain), (f"with {usual:g} of the magnetic", mixed)):
                off = np.abs(db(field) - db(right))
                print(f"      {label:27s}: more than 3 dB off {100 * np.mean(off > 3):5.1f}%, more than 1 dB {100 * np.mean(off > 1):5.1f}%, "
                      f"most {off.max():5.1f} dB, within 30 dB of the peak {off[level > -30].max():5.1f} dB", flush=True)


if __name__ == "__main__":
    main()
