"""timing.py TREE CODEX_FOLDER MESH.npy full|codex|graded pec|all AZIMUTHS ELEVATIONS GHZ[,GHZ…] SCRATCH: one run, what it told first and what it took.
"graded": survey size, creases, fins and tips graded, compressed on disk. "codex": nothing set but 26 GB. One run at a time, in a fresh process."""
import json, os, subprocess, sys, threading, time
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
tree, codex, mesh, who, skin, na, ne, ghz, scratch = sys.argv[1:]
import numpy as np
import psutil
az, el, ghz = np.linspace(0, 360, int(na), endpoint=False), np.linspace(0, 30, int(ne)) if int(ne) > 1 else np.zeros(1), [float(g) for g in ghz.split(",")]
if len(ghz) == 3 and ghz[2] > 20:
    ghz = list(np.linspace(ghz[0], ghz[1], int(ghz[2])))


def main():
    t, most, over, told = np.load(mesh), [0], threading.Event(), {}
    os.makedirs(scratch, exist_ok=True)
    free = psutil.disk_usage(scratch).free
    low = [free]

    def watch():
        me = psutil.Process()
        while not over.wait(.3):
            total = 0
            for p in [me, *me.children(recursive=True)]:
                try:
                    total += p.memory_info().rss
                except psutil.Error:
                    pass
            most[0], low[0] = max(most[0], total), min(low[0], psutil.disk_usage(scratch).free)
    threading.Thread(target=watch, daemon=True).start()
    try:
        if who == "full":
            sys.path[:0] = [tree, tree + "/tools/GHOST"]
            from GRIM_Backend.po.calculation import full_wave as fw
            from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
            a, e = (np.radians(q.ravel()) for q in np.meshgrid(az, el, indexing="ij"))
            r = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1)
            z = None if skin == "pec" else np.full((1, len(ghz)), (1.4 + 65j) / 376.730313668)
            shape = MeshShape(t)
            plan = fw.Plan(fw.Size.of(shape, 0. if z is None else 1.), ghz, len(r), z)
            top, side = plan.largest()
            even = fw.even(fw.skin_of(shape), side)
            plan.counted(len(even.faces), side)
            told = dict(s=plan.seconds(fw.measured_speed(even, top)), gb=plan.bytes() / 1e9, disk=0)
            begun = time.time()
            _, n = fw.solved_fields(shape, r, ghz, impedance=z)
            n = max(n)
        else:
            sys.path.insert(0, codex)
            from fullwave import solve, plan_summary
            o = dict(memory_gb=26.)
            if who == "graded":
                o.update(quality="survey", fin_refine=True, tip_refine=True, grading=.5, scratch_dir=scratch, pack_scratch=True, rank_tolerance=3e-5,
                         scratch_gb=45., **(dict(algorithm="axial", share=.01) if skin == "pec" else dict(algorithm="symmetric", projection_looks=181)))
            spec = {} if skin == "pec" else dict(blocks={"*": dict(plus="air", minus="pec", impedance=[1.4, 65.])})
            p = solve(t, ghz, az, el, options=o, plan=True, progress=None, **spec)
            s = plan_summary(p)
            told = dict(s=s["estimated_seconds"] + s["mesh_seconds"], gb=s["estimated_bytes"] / 1e9, disk=s["estimated_disk_bytes"] / 1e9)
            begun = time.time()
            n = max(d["dof"] for d in solve(t, ghz, az, el, options=o, progress=None, **spec).diagnostics)
        said = f"{n:,} unknowns, {time.time() - begun:.0f} s, {most[0] / 1e9:.1f} GB, disk {(free - low[0]) / 1e9:.1f} GB"
    except (ValueError, MemoryError, RuntimeError) as x:
        said = f"REFUSED {str(x)[:140]}"
    over.set()
    print(f"{os.path.basename(mesh)[:-4]} {who} {skin} {len(az) * len(el)} looks, {len(ghz)} x {ghz[0]:g}-{ghz[-1]:g} GHz | told {json.dumps({k: round(float(v), 1) for k, v in told.items()})} | {said}", flush=True)


if __name__ == "__main__":
    main()
