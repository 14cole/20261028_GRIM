"""on_windows.py CHECKOUT: "Full wave" on this computer, for a Windows runner. Works on Linux too.

The solver's process killed early (killed_early.py), GRIM killed during a run (left_alone.py), the ball against its exact
series and the can against GHOST (known.py), time and memory told and used (time_and_memory.py), a run that is canceled.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time

HERE, tree = os.path.dirname(os.path.abspath(__file__)), os.path.abspath(sys.argv[1])


def python(*arguments, limit=900):
    begun = time.time()
    done = subprocess.run([sys.executable, "-W", "ignore", *map(str, arguments)], capture_output=True, text=True, timeout=limit)
    print("\n".join("   " + line for line in (done.stdout + done.stderr[-1500:]).strip().splitlines()) + f"\n   ({time.time() - begun:.0f} s, exit code {done.returncode})", flush=True)


def cancel():
    sys.path[:0] = [tree, tree + "/tools/GHOST"]
    import multiprocessing
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    folder = tempfile.mkdtemp()
    for wait in (0.0, 1.0, 8.0, 25.0):
        begun, asked = time.time(), []

        def stop():
            if time.time() - begun >= wait:
                asked.append(time.time())
                return True
            return False

        try:
            estimate_body_from_mesh(tree + "/GRIM_Backend/po/example/rocket.exo", units="inches", output_grim=os.path.join(folder, "x.grim"),
                                    frequencies_ghz=[5.0], azimuths_deg=list(range(360)), elevations_deg=[0.0], full_wave=True, cancel_check=stop)
            said = "solved"
        except InterruptedError as exc:
            said = str(exc)
        print(f"canceled after {wait:g} s: ended {time.time() - asked[0]:.2f} s later: {said} Files: {os.listdir(folder)}; processes: "
              f"{[each.name for each in multiprocessing.active_children()]}, threads {threading.active_count()}", flush=True)


def main():
    print(f"Python {sys.version.split()[0]}, {sys.platform}, {os.cpu_count()} processors", flush=True)
    kit = tempfile.mkdtemp()
    bodies = os.path.join(HERE, "../../checks/full_wave/bodies.py")
    for words, arguments in (("killed early", (os.path.join(HERE, "killed_early.py"), tree)), ("GRIM killed", (os.path.join(HERE, "left_alone.py"), tree)),
                             ("canceled", (__file__, tree, "cancel")), ("the kit", (bodies, tree, kit)),
                             ("known answers", (os.path.join(HERE, "known.py"), tree, kit, "names=ball;can")),
                             ("time and memory", (os.path.join(HERE, "time_and_memory.py"), tree, kit, "ghz=1;2;3;4"))):
        print(words + ":", flush=True)
        try:
            python(*arguments)
        except subprocess.TimeoutExpired:
            print("   WRONG: not done after 15 minutes", flush=True)


if __name__ == "__main__":
    cancel() if sys.argv[2:3] == ["cancel"] else main()
