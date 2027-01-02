"""run_full_wave.py TREE MESH.npy GHZ OUT.npz [impedance=1.4+65j]: one run of "Full wave" as the tab makes it. Looks as in run_codex.py."""
import os, sys, threading, time, json
tree, mesh, ghz, out, *rest = sys.argv[1:]
sys.path[:0] = [tree, tree + "/tools/GHOST"]
import numpy as np
import psutil


def main():
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    a, e = (q.ravel() for q in np.meshgrid(np.arange(-90., 91.), [0., 10., 20., 30.]))
    p, q = np.radians(a), np.radians(e)
    r = np.stack([np.cos(q) * np.cos(p), np.cos(q) * np.sin(p), np.sin(q)], 1)
    z = None if not rest else np.array([[complex(rest[0].split("=")[1]) / 376.730313668]])
    most, over = [0], threading.Event()

    def watch():
        me = psutil.Process()
        while not over.wait(.5):
            total = 0
            for each in [me, *me.children(recursive=True)]:
                try:
                    total += each.memory_info().rss
                except psutil.Error:
                    pass
            most[0] = max(most[0], total)
    threading.Thread(target=watch, daemon=True).start()
    begun, first = time.time(), []
    shape = MeshShape(np.load(mesh))
    f, n = fw.solved_fields(shape, r, [float(ghz)], impedance=z, report=lambda s: first.append((time.time() - begun, s)))
    told = dict(took=time.time() - begun, unknowns=n[0], peak_gb=most[0] / 1e9, first_told=first[:1])
    np.savez(out, F=f[:, 0], told=json.dumps(told))
    print(json.dumps(told))


if __name__ == "__main__":
    main()
