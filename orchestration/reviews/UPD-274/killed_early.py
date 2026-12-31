"""killed_early.py CHECKOUT: the solver's own process ends while it starts, or soon after.

As when there is no memory left for it, or a virus scanner stops it. Does GRIM say so, or wait forever? A small body and
the example rocket, killed at several moments. 10 s later the run is canceled, as a person would. Each case has a Python of
its own, which is stopped after 40 s.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

tree = os.path.abspath(sys.argv[1])


def one(wait, body):
    import psutil
    sys.path[:0] = [tree, tree + "/tools/GHOST", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../checks/full_wave")]
    from bodies import box, write_stl
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    folder = tempfile.mkdtemp()
    small = os.path.join(folder, "box.stl")
    write_stl(small, box((0, 0, 0), (0.1, 0.3, 0.05)))
    mesh, units = (small, "meters") if body == "box" else (tree + "/GRIM_Backend/po/example/rocket.exo", "inches")
    ended = []

    def kill():
        me = psutil.Process()
        while True:
            for child in me.children():
                if "spawn_main" in " ".join(child.cmdline()):
                    time.sleep(wait)
                    child.kill()
                    ended.append(time.time())
                    return
            time.sleep(0.005)

    threading.Thread(target=kill, daemon=True).start()
    try:
        estimate_body_from_mesh(mesh, units=units, output_grim=os.path.join(folder, "out.grim"), frequencies_ghz=[5.0],
                                azimuths_deg=[0.0, 40.0], elevations_deg=[0.0], full_wave=True,
                                cancel_check=lambda: bool(ended) and time.time() - ended[0] > 10.0)
        said = "solved before it was killed"
    except Exception as exc:
        said = f"{type(exc).__name__}: {exc}"
    print(f"{time.time() - ended[0] if ended else 0:.1f} s later: {said}", flush=True)
    os._exit(0)


def main():
    cases = [(wait, body) for body in ("box", "rocket") for wait in (0.0, 0.1, 0.3, 1.0, 3.0)]

    def run(case):
        try:
            done = subprocess.run([sys.executable, "-W", "ignore", __file__, tree, "one", str(case[0]), case[1]], capture_output=True,
                                  text=True, timeout=40)
            return (done.stdout + done.stderr[-600:]).strip()
        except subprocess.TimeoutExpired:
            return "WRONG: waits forever, Cancel is not heard either (stopped after 40 s)"

    with ThreadPoolExecutor(2) as pool:
        said = list(pool.map(run, cases))
    for (wait, body), each in zip(cases, said):
        print(f"{body}, killed {wait:g} s after its start: {each[:330]}", flush=True)


if __name__ == "__main__":
    one(float(sys.argv[3]), sys.argv[4]) if sys.argv[2:3] == ["one"] else main()
