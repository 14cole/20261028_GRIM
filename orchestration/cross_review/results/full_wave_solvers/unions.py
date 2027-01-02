"""unions.py TREE CODEX_FOLDER BOARD: what Codex's solver made of solids that touch or cross (odd_NAME_codex.npy from odd_both.py), against
"Full wave" on one solid that manifold3d joined from them."""
import os, sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.argv = [*sys.argv[:4], "none"]
import pathlib, runpy
import numpy as np


def main():
    m = runpy.run_path(str(pathlib.Path(__file__).parent / "both.py"), run_name="m")
    import bodies, manifold3d as m3
    az, el, odd = np.arange(-90., 91., 2.), np.array([0., 20.]), bodies.odd_meshes()
    can = bodies.turned(bodies.CAN, 36)

    def solid(t):
        p, i = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
        return m3.Manifold(m3.Mesh64(p, i.reshape(-1, 3).astype(np.uint64)))
    for name, cut in (("fins_go_into_can", len(can)), ("fin_touches_can", len(can)), ("box_stands_on_box", 12), ("boxes_cross", 12)):
        t = odd[name]
        whole, rest = solid(t[:cut]), t[cut:]
        for k in range(0, len(rest), 12):
            part = rest[k:k + 12]
            whole = whole + solid(part)
        mesh = whole.to_mesh64()
        t = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts).astype(np.int64)]
        try:
            f, n = m["by_full_wave"](t, [1.5], az, el)
            print(name, len(whole.decompose()), "solid,", n, "unknowns:", m["told"](np.load(f"odd_{name}_codex.npy"), f[:, :, 0, :2].reshape(-1, 2)), flush=True)
        except ValueError as x:
            print(name, x, flush=True)


if __name__ == "__main__":
    main()
