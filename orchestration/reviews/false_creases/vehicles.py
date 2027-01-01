"""vehicles.py CHECKOUT MESH.npy GHZ REFERENCE.npz [MESH.npy GHZ REFERENCE.npz ...]

"Solve the round body with GHOST" on finned vehicles of bare metal, with the false creases and without them, against
full wave. CHECKOUT is one with trial.diff. MESH holds triangles in meters, the nose toward +z (UPD-280/other_meshers.py
makes them by the mesh table). REFERENCE holds F in meters, 724 looks by VV and HH, as accuracy_goal/references does:
elevations 0, 10, 20 and 30, each with 181 azimuths from the nose to the tail. Looks above -40 dBsm count.
"""
import pathlib
import sys
import time

import numpy as np


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def main():
    checkout = pathlib.Path(sys.argv[1]).resolve()
    sys.path[:0] = [str(checkout), str(checkout / "tools/GHOST"),
                    str(pathlib.Path(__file__).resolve().parents[2] / "checks/full_wave")]
    import bodies
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    from GRIM_Backend.po.calculation import mesh_estimate as m, round_body

    el, aspect = (each.ravel() for each in np.meshgrid([0.0, 10.0, 20.0, 30.0], np.arange(181.0), indexing="ij"))
    frame = m.to_axis_frame(np.eye(3))
    r, v, h = bodies.looks_of(90.0 - aspect, el)
    looks = r @ frame
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(looks)])
    turn = np.einsum("aix,bix->iab", own, np.stack([v, h]))

    def in_the_tab(field):
        """(look, [VV, HH]) of the tab, from VV, HH and VH about the axis of the body."""
        return np.einsum("iac,iab,ibc->ic", turn, field[:, 0][:, [0, 2, 2, 1]].reshape(len(r), 2, 2), turn)

    for mesh, ghz, reference in zip(sys.argv[2::3], map(float, sys.argv[3::3]), sys.argv[4::3]):
        begun, right = time.time(), level(np.load(reference)["F"])
        shape = m.MeshShape(m.to_axis_frame(np.load(mesh) @ np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])))
        body = round_body.find_round_body(shape.triangles, shape.skin)
        triangles, skin = round_body.mesh_of(body, round_body.NEAR * m.C0 / (ghz * 1e9))
        strips, whole = m.MeshBody(m.MeshShape(triangles, skin=skin)), m.MeshBody(shape)
        edges = whole.edges_at([ghz])
        real = m._real_edges(edges, body, shape.triangles)
        change = in_the_tab(round_body.solved_fields(body, looks, [ghz]) - strips.fields(looks, [ghz], workers=2))
        now, then = (in_the_tab(whole.fields(looks, [ghz], edges=some, workers=2)) for some in (edges, real))
        false, seen = level(now - then), right > -40
        near = seen & (aspect <= 30)[:, None]
        print(f"{pathlib.Path(mesh).stem} at {ghz:g} GHz: {len(shape.triangles):,} triangles, "
              f"{len(edges.length) - len(real.length)} of {len(edges.length)} pieces of edge are false; their field: "
              f"median {np.median(false):.0f}, most {false.max():.0f} dBsm; {time.time() - begun:.0f} s")
        for words, field in (("check box now", now + change), ("check box without them", then + change),
                             ("PO alone now", now), ("PO alone without them", then)):
            off = np.abs(level(field) - right)
            print(f"   {words:22}  {100 * np.mean(off[seen] < 3):5.1f}% within 3 dB, "
                  f"{100 * np.mean(off[seen] < 1):4.1f}% within 1, mean {off[seen].mean():.2f} dB; "
                  f"within 30 degrees of the nose {100 * np.mean(off[near] < 3):4.1f}%", flush=True)


if __name__ == "__main__":
    main()
