"""two_shares.py CHECKOUT FOLDER MESH GHZ [shares=0;0.05;0.01] [most=3] [floor=-40]: "Full wave" on the false resonances
of the electric field equation, with several shares of the magnetic one.

The triangles are those that the checkout makes for this frequency. Near a frequency f the eigenvalues w of Z^-1 dZ/df
lie at 1/(f - f0), so f - 1/w are the zeros of the matrix Z of the electric equation. Right on the MOST ones next to GHZ
the body is solved with every share and compared with the mean of the electric equation's results well beside them.
MESH is NAME of FOLDER/cad_NAME.npy (triangles in meters, nose at +z) or a name of bodies.odd_meshes().
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option                            # reads the arguments, too


def main():
    import numpy as np
    from scipy.linalg.lapack import cgetrs
    from scipy.sparse.linalg import LinearOperator, eigs
    from bodies import odd_meshes
    from ghost_backend.assembly.fields import radar_frame_basis
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    folder, name, ghz = sys.argv[2], sys.argv[3], float(sys.argv[4])
    shares = [float(x) for x in option.get("shares", "0;0.05;0.01").split(";")]
    floor, threads = float(option.get("floor", -40)), int(os.environ.get("THREADS", "4"))
    turn = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    path = os.path.join(folder, f"cad_{name}.npy")
    mesh = np.load(path) @ turn if os.path.exists(path) else dict(odd_meshes())[name]
    looks, _basis = radar_frame_basis(np.arange(-90.0, 91.0, 2.0), np.array([0.0, 10.0, 20.0, 30.0]), 90.0)
    begun = time.time()
    shape = MeshShape(to_axis_frame(mesh))
    skin = fw.even(fw.skin_of(shape), fw.Size.of(shape).side(ghz))

    def filled(at, share):
        fw._SHARE = share                               # it stays set: the incoming wave has it, too
        system = fw.System(skin, at, threads)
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

    def zeros(many):
        return eigs(LinearOperator((count, count), times, dtype=complex), k=many, which="LM", tol=1e-5,
                    return_eigenvectors=False)

    near = sorted((ghz - 1.0 / zeros(16)).tolist(), key=lambda f: abs(f.real - ghz))
    false = [f for f in near if abs(f.imag) < 2e-5 * ghz and abs(f.real - ghz) < 0.02 * ghz]
    print(f"== {name}, {ghz:g} GHz, {count:,} unknowns: {len(false)} false resonances nearby: "
          + ", ".join(f"{1e3 * f.real:.2f}" for f in sorted(false, key=lambda f: f.real))
          + f" MHz ({time.time() - begun:.0f} s)", flush=True)
    for start in false[:int(option.get("most", 3))]:
        at = start.real
        for _again in range(2):
            system = filled(at, 0.0)
            system.factor()
            zero = at - 1.0 / zeros(1)[0]
            at = zero.real
        half = max(abs(zero.imag), 1e-7 * ghz)
        sides = [solved(at + sign * 60.0 * half, 0.0) for sign in (-1, 1)]
        right = sum(sides) / 2.0
        level = db(right)
        strong = level > floor
        print(f"   {1e3 * at:.4f} MHz, half width {1e3 * half:.4f} MHz; the two sides differ by up to "
              f"{db(sides[0] - sides[1]).max():.0f} dBsm, the strongest look has {level.max():.0f} dBsm "
              f"({time.time() - begun:.0f} s)", flush=True)
        for share in shares:
            field = solved(at, share)
            wrong, off = db(field - right), np.abs(db(field) - level)[strong]
            print(f"      share {share:<5g}: wrong by {np.median(wrong):6.1f} dBsm in the middle, {wrong.max():6.1f} at most; "
                  f"of {strong.sum()} looks above {floor:g} dBsm within 3 dB {100 * (off < 3).mean():5.1f}%, within 1 dB "
                  f"{100 * (off < 1).mean():5.1f}%, most {off.max():5.1f} dB", flush=True)


if __name__ == "__main__":
    main()
