"""odd_both.py TREE CODEX_FOLDER BOARD MESH full|codex: difficult meshes of bodies.odd_meshes() and some more, 1.5 GHz, 91 azimuths, elevations 0 and 20."""
import os, sys, time
os.environ["OPENBLAS_NUM_THREADS"] = "1"
name, who = sys.argv[4:6]
sys.argv = [*sys.argv[:4], "none"]
import pathlib, runpy
import numpy as np
m = runpy.run_path(str(pathlib.Path(__file__).parent / "both.py"), run_name="m")
import bodies
az, el = np.arange(-90., 91., 2.), np.array([0., 20.])
a, e = (q.ravel() for q in np.meshgrid(az, el, indexing="ij"))
odd = bodies.odd_meshes()
can, ball = bodies.turned(bodies.CAN, 36), bodies.ball_mesh(.1, 3)
odd["needles_can_720_sides"] = bodies.turned(bodies.CAN, 720)
odd["small_ball_beside_can"] = np.concatenate([can, bodies.ball_mesh(.002, 2) + [.13, 0, 0]])
odd["balls_1mm_apart"] = np.concatenate([ball, ball + [0, .201, 0]])
odd["box_t_junctions"] = np.concatenate([bodies.box((-.1, -.1, -.1), (.1, .1, .1))[:-1], (lambda q: np.stack([np.stack([q[0], q[1], (q[1] + q[2]) / 2]), np.stack([q[0], (q[1] + q[2]) / 2, q[2]])]))(bodies.box((-.1, -.1, -.1), (.1, .1, .1))[-1])])
same = {"ball_in_ball": "ball", "can_some_faces_turned": "can", "can_inside_out": "can", "can_some_triangles_twice": "can", "needles_can_720_sides": "can", "can": "can", "small_ball_beside_can": "can"}
# The union drawn as one solid, for solids that touch: the boxes.
t = odd[name] * (1e-3 if "milli" in name else 1)
begun = time.time()
try:
    f, d = m["by_codex" if who == "codex" else "by_full_wave"](t, [1.5], az, el)
    f = f[:, :, 0, :2].reshape(-1, 2)
    np.save(f"odd_{name}_{who}.npy", f)
    said = f"solved, {d[0]['dof'] if who == 'codex' else d[0]} unknowns, {time.time() - begun:.0f} s"
    if who == "codex":
        said += f", {len(d[0]['alerts'])} alerts" + (f" ({d[0]['alerts'][0][:90]})" if d[0]["alerts"] else "")
    if name in same:
        known = np.broadcast_to(bodies.ball_field(.1, 1.5), (len(a), 2)) if same[name] == "ball" else bodies.round_field(bodies.CAN, [1.5], a, e)[:, 0]
        said += "; " + m["told"](f, known)
except (ValueError, MemoryError, RuntimeError, ArithmeticError) as x:
    said = f"REFUSED {x}"
print(f"{name} | {who} | {said}", flush=True)
