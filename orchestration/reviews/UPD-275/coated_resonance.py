"""coated_resonance.py CHECKOUT KIT MESH[;MESH …] GHZ Z [where=all|half] [most=2] [near=0.03]: coated bodies right on a false resonance.

With a coating that hardly loses anything the field inside the closed skin can swing by itself, as in a metal box, at single
frequencies. They are found here on GRIM's own triangles with its own matrix, without the loss that GRIM gives the inner side
of a coating and without the share of the magnetic equation on metal: near a frequency f the eigenvalues w of Z^-1 dZ/df lie at
1/(f - f0). On the MOST ones that change most looks the body is solved so and as GRIM solves it, and both are compared
with the exact series for the ball coated all over, with GHOST for a case of coated_round.py such as can/front (where the
coating is on that part only), and else with the mean of the plain solution's results on both sides of the resonance.

Z is in ohm; where=half coats the half with y > 0 only. MESH: "ball", a name of bodies.odd_meshes() or a case of coated_round.py.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option                            # reads the arguments, too


def main():
    import numpy as np
    from scipy.linalg.lapack import cgetrs
    from scipy.sparse.linalg import LinearOperator, eigs
    from bodies import ball_mesh, odd_meshes
    from coated_round import BODIES, ETA0, coated_ball, ghost, turned_in_parts
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    ghz, z = float(sys.argv[4]), complex(sys.argv[5]) / ETA0
    where, near = option.get("where", "all"), float(option.get("near", 0.03))
    az, el = (q.ravel() for q in np.meshgrid(np.arange(-90.0, 91.0, 2.0), [0.0, 10.0, 20.0, 30.0]))
    a, e = np.radians(az), np.radians(el)
    frame = to_axis_frame(np.eye(3))
    looks = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1) @ frame
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(looks)])
    turn = np.einsum("aix,bix->iab", own, np.stack([np.stack([-np.sin(e) * np.cos(a), -np.sin(e) * np.sin(a), np.cos(e)], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1)]))
    known = dict(odd_meshes(), ball=ball_mesh(0.1, 4))
    usual = fw._SHARE, fw._LOSS
    for name in sys.argv[3].split(";"):
        begun, (body, _, part) = time.time(), name.partition("/")
        if body in BODIES and body != "ball":
            line, _frequencies, parts = BODIES[body]
            on = parts[part] if part else range(len(line) - 1)
            skins = [int(i in on) for i in range(len(line) - 1)]
            mesh, coat = turned_in_parts(line, skins)
        else:
            line, mesh = None, known[name]
            coat = np.ones(len(mesh), int) if where == "all" else (mesh[:, :, 1].mean(axis=1) > np.median(mesh[..., 1])).astype(int)
        shape = MeshShape(to_axis_frame(mesh))
        skin = fw.skin_of(shape)._replace(coat=coat.astype(np.int32))
        skin = fw.even(skin, fw.Size.of(shape, float(coat @ shape.area / shape.area.sum())).side(ghz, float(fw.finer_for(np.array([[z]]), 1)[0])))
        table = np.array([0.0, z])

        def filled(at, how):
            fw._SHARE, fw._LOSS = how
            system = fw.System(skin, at, fw.threads_here(), table)
            system.fill()
            return system

        def solved(at, how):
            system = filled(at, how)
            system.factor()
            got = system.fields(looks)[:, [0, 2, 2, 1]].reshape(-1, 2, 2)
            return np.einsum("iac,icd,ibd->iab", turn, got, turn)[:, [0, 1], [0, 1]]

        plain = 0.0, 0.0
        slope = (filled(ghz + 5e-4, plain).matrix - filled(ghz - 5e-4, plain).matrix) / 1e-3
        system = filled(ghz, plain)
        count = system.size
        system.factor()

        def times(x):
            return cgetrs(system.factors, system.order, (slope @ x.astype(np.complex64))[:, None], trans=1)[0][:, 0].astype(complex)

        found = eigs(LinearOperator((count, count), times, dtype=complex), k=16, which="LM", tol=1e-5, return_eigenvectors=False)
        zeros = sorted((ghz - 1 / found).tolist(), key=lambda f: abs(f - ghz))
        if option.get("list"):
            print("   all zeros found, in MHz:", ", ".join(f"{1e3 * f.real:.1f}{1e3 * f.imag:+.2f}j" for f in zeros))
        false = [f for f in zeros if abs(f.imag) < 2e-3 + 0.15 * abs(f.real - ghz) and abs(f.real - ghz) < near]      # found from afar they are off
        print(f"== {name}, {100 * coat.mean():.0f}% of the triangles with {z * ETA0:.3g} ohm, {count:,} unknowns, {ghz:g} GHz: {len(false)} false resonances nearby: "
              + ", ".join(f"{1e3 * f.real:.2f}{1e3 * f.imag:+.3f}j" for f in sorted(false, key=lambda f: f.real)) + f" MHz ({time.time() - begun:.0f} s)", flush=True)
        for start in false[:int(option.get("most", 2))]:
            at = start.real
            for _again in range(4):
                system = filled(at, plain)
                system.factor()
                close = at - 1 / eigs(LinearOperator((count, count), times, dtype=complex), k=1, which="LM", tol=1e-5, return_eigenvectors=False)[0]
                at = close.real
            half = max(abs(close.imag), 1e-7 * ghz)
            if half > 3e-3:
                print(f"   {1e3 * at:.2f} MHz: half width {1e3 * half:.1f} MHz, not a false one")
                continue
            if name == "ball" and where == "all":
                right, words = np.full((len(looks), 2), coated_ball(0.1, at, z)), "against the exact series"
            elif line is not None:
                right, words = ghost(line, skins, [at], az, el, np.array([[0.0], [z]]))[:, 0], "against GHOST"
            else:
                aside = [solved(at + sign * 60 * half, plain) for sign in (-1, 1)]
                right, words = sum(aside) / 2, f"the two sides differ by up to {np.abs(db(aside[0]) - db(aside[1])).max():.2f} dB"
            level = db(right) - db(right).max(axis=0)
            print(f"   {1e3 * at:.4f} MHz, half width {1e3 * half:.4f} MHz; {words}")
            for label, field in (("without a remedy", solved(at, plain)), ("as GRIM solves it", solved(at, usual))):
                off = np.abs(db(field) - db(right))
                print(f"      {label:17s}: more than 3 dB off {100 * np.mean(off > 3):5.1f}%, more than 1 dB {100 * np.mean(off > 1):5.1f}%, "
                      f"most {off.max():5.1f} dB, within 30 dB of the peak {off[level > -30].max():5.1f} dB", flush=True)


if __name__ == "__main__":
    main()
