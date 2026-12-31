"""left_alone.py CHECKOUT: does the solver's own process end when GRIM is killed in the middle of a full-wave run?"""
import multiprocessing
import os
import subprocess
import sys
import tempfile
import threading
import time

tree = os.path.abspath(sys.argv[1])


def child(folder):
    sys.path[:0] = [tree, tree + "/tools/GHOST"]
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

    def tell():
        while True:
            for each in multiprocessing.active_children():
                if each.name == "grim-full-wave":
                    print(each.pid, flush=True)
                    return
            time.sleep(0.05)

    threading.Thread(target=tell, daemon=True).start()
    estimate_body_from_mesh(tree + "/GRIM_Backend/po/example/rocket.exo", units="inches", output_grim=folder + "/out.grim",
                            frequencies_ghz=[2.4, 2.6, 2.8, 3.0], azimuths_deg=range(360), elevations_deg=[0.0], full_wave=True)


def main():
    import psutil
    with tempfile.TemporaryDirectory() as folder:
        for wait in (3.0, 15.0):
            grim = subprocess.Popen([sys.executable, "-W", "ignore", __file__, tree, "child", folder], stdout=subprocess.PIPE, text=True)
            solver = psutil.Process(int(grim.stdout.readline()))
            time.sleep(wait)
            grim.kill()
            grim.wait()
            begun = time.time()
            while solver.is_running() and solver.status() != psutil.STATUS_ZOMBIE and time.time() - begun < 90:
                time.sleep(0.05)
            going = solver.is_running() and solver.status() != psutil.STATUS_ZOMBIE
            print(f"GRIM killed after {wait:g} s: its solver process {'STILL GOES ON after 90 s' if going else f'ended {time.time() - begun:.1f} s later'}; "
                  f"files left: {os.listdir(folder)}", flush=True)
            if going:
                solver.kill()


if __name__ == "__main__":
    child(sys.argv[3]) if sys.argv[2:3] == ["child"] else main()
