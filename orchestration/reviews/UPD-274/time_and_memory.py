"""time_and_memory.py CHECKOUT KIT [ghz=1;2;3;4] [looks=360] [folder=FOLDER runs=codex:1.5]: what the tab tells, and what a run takes.

The example rocket (or cad_NAME.npy of FOLDER, meters, nose at +z) in full wave at each frequency by itself: seconds and
gigabytes as the tab reckons them beside Solve, the seconds of the whole run with its file, and the most memory that the
solver's own process had.
"""
import os
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import option, tree                          # reads the arguments, too


def watched(work):
    """Do it, and tell the seconds and the most bytes of the process that it starts."""
    import psutil
    most, over = [0], threading.Event()

    def look():
        while not over.is_set():
            for child in psutil.Process().children():
                try:
                    had = child.memory_info()
                    most[0] = max(most[0], getattr(had, "peak_wset", had.rss))
                except psutil.Error:
                    pass
            time.sleep(0.05)

    thread = threading.Thread(target=look)
    thread.start()
    begun = time.time()
    try:
        work()
    finally:
        took = time.time() - begun
        over.set()
        thread.join()
    return took, most[0]


def main():
    import numpy as np
    from bodies import write_stl
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, estimate_body_from_mesh, to_axis_frame
    folder, looks = tempfile.mkdtemp(), int(option.get("looks", 360))
    turn = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    runs = [each.split(":") for each in option["runs"].split(";")] if "runs" in option else [
        ("rocket", ghz) for ghz in option.get("ghz", "1;2;3;4").split(";")]
    fw.measured_speed(fw.even(fw.skin_of(MeshShape(to_axis_frame(read_surface_blocks(tree + "/GRIM_Backend/po/example/rocket.exo")[0]) * 0.0254)), 0.05), 1.0)
    for name, ghz in runs:
        ghz = float(ghz)
        if name == "rocket":
            mesh, units, scale = tree + "/GRIM_Backend/po/example/rocket.exo", "inches", 0.0254
        else:
            mesh, units, scale = os.path.join(folder, name + ".stl"), "meters", 1.0
            write_stl(mesh, np.load(f"{option['folder']}/cad_{name}.npy") @ turn)
        shape = MeshShape(to_axis_frame(read_surface_blocks(mesh)[0]))
        size, begun = fw.Size.of(shape), time.time()
        skin = fw.even(fw.skin_of(shape), size.side(ghz, scale) / scale)
        speed = fw.measured_speed(skin, ghz * scale)            # as if the units of the mesh were meters
        tried = time.time() - begun
        size = size.counted(len(skin.faces), ghz, scale)
        told, bytes_told = fw.seconds_of(size, [ghz], looks, speed, scale), size.bytes(ghz, looks, scale)
        most = {}

        def solve():
            most.update(estimate_body_from_mesh(mesh, units=units, output_grim=os.path.join(folder, "x.grim"), frequencies_ghz=[ghz],
                                                azimuths_deg=[360.0 * i / 360 for i in range(360)], elevations_deg=[float(e) for e in range(looks // 360)], full_wave=True))

        took, had = watched(solve)
        print(f"{name}, {ghz:g} GHz, {looks} looks, {1.5 * len(skin.faces):,.0f} unknowns: told {told:.0f} s and {bytes_told / 1e9:.2f} GB (after {tried:.1f} s of trying); "
              f"took {took:.0f} s and {had / 1e9:.2f} GB, {took / told:.2f} and {had / bytes_told:.2f} times", flush=True)


if __name__ == "__main__":
    main()
