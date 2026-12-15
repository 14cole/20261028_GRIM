"""Launch the pinned exploratory runner with output redirection and explicit thread caps."""

import atexit
import builtins
import json
import os
import sys
import time
from pathlib import Path
from time import perf_counter

import psutil
from common import GEO, sha, verify_native, write
from watch import Watch


def main():
    out = Path(sys.argv[1]).resolve()
    g = Path.cwd().parent.resolve()
    assert not (out / "fields").exists()
    proc = psutil.Process()
    write(out / "pid.tmp", dict(pid=proc.pid))
    (out / "pid.tmp").rename(out / "pid.json")

    def at_exit():
        write(
            out / "atexit.json",
            dict(pid=os.getpid(), mem=proc.memory_info()._asdict(), cpu=proc.cpu_times()._asdict()),
        )

    atexit.register(at_exit)
    sys.path.insert(0, str(g))
    from ghost_backend import run_local_monostatic_exploratory as driver
    from ghost_backend.compressed import hmatrix
    from ghost_backend.execution.options import (
        hmatrix_experiment,
        hmatrix_projection_check,
        sheet_pairing,
    )
    from ghost_backend.runs import exploratory

    assert (
        Path(driver.__file__).resolve()
        == g / "ghost_backend" / "run_local_monostatic_exploratory.py"
    )
    assert Path(driver.GEOMETRY_FILE).resolve() == g / "ghost_backend" / "airfoil.geo"
    assert sha(Path(driver.GEOMETRY_FILE)) == GEO
    assert (
        driver.GEOMETRY_UNITS == "inches"
        and driver.MESH_MODE == "global"
        and driver.PANELS_PER_WAVELENGTH == 20
    )
    assert (
        driver.ANGLE_BATCH_SIZE == 256
        and driver.FACTORIZATION == "compressed"
        and driver.BASIS_ORDER == 1
    )
    assert not driver.MESH_GRADING and driver.MAX_PANELS == 100000
    assert driver.FREQUENCIES_GHZ == list(range(1, 11)) and driver.AZIMUTHS_DEG == list(range(361))
    assert (
        hmatrix_projection_check() == (sys.argv[4] == "projection")
        and sheet_pairing() == "separate"
        and hmatrix_experiment() == "standard"
    )
    assert hmatrix.EXTENDED_CLUSTER_LIMIT == 1024 and os.environ["GHOST_2D_MIRROR_LU"] == "0"
    native = verify_native(g)
    native.update(
        pid=os.getpid(),
        runner=driver.__file__,
        runner_sha256=sha(Path(driver.__file__)),
        extended_cluster_limit=hmatrix.EXTENDED_CLUSTER_LIMIT,
        projection=hmatrix_projection_check(),
        sheet_pairing=sheet_pairing(),
        experiment=hmatrix_experiment(),
        affinity=proc.cpu_affinity(),
    )
    write(out / "native.json", native)
    watch = Watch(out, proc)
    watch.start()
    atexit.register(watch.finish)
    mode, case, profile = sys.argv[2:5]
    if case == "pause-test":
        watch.position = "intentional wait"
        begin = perf_counter()
        time.sleep(4.5)
        write(
            out / "intervals.json",
            [dict(ghz=0, start=begin, end=perf_counter(), seconds=perf_counter() - begin)],
        )
        return
    from experiment import Observer

    obs = Observer(out, mode, profile)
    obs.install()
    if profile == "admission":
        from admission import instrument

        instrument(obs)
    if profile in ("memory", "memory-norm"):
        from peak import instrument

        instrument(obs)
    if case.startswith("geometry-"):
        from geometry import run

        return run(out, case[9:], obs, watch, profile)
    driver.OUTPUT_DIR = str(out / "fields")
    driver.FREQUENCIES_GHZ = [int(f) for f in case.split(",")]
    assert all(1 <= f <= 10 for f in driver.FREQUENCIES_GHZ)
    select = exploratory.select_exploratory_mesh

    def limited(*args, **kw):
        kw["execution_overrides"] = dict(
            kw["execution_overrides"], assembly_threads=4, blas_threads=4
        )
        mesh, opts, details = select(*args, **kw)
        print("Resolved settings", json.dumps(opts, sort_keys=True), flush=True)
        return mesh, opts, details

    exploratory.select_exploratory_mesh = limited
    intervals = []

    def logged(message, *args, **kw):
        now = perf_counter()
        if message.startswith("Frequency "):
            intervals.append(dict(ghz=int(message.split(": ")[1].split()[0]), start=now))
            watch.position = obs.position = intervals[-1]["ghz"]
            if profile.startswith("lock-"):
                from lock_control import instrument

                instrument(obs)
        elif message.startswith("Completed in "):
            intervals[-1].update(
                end=now,
                seconds=now - intervals[-1]["start"],
                cumulative_peak=proc.memory_info().peak_wset,
            )
            write(out / "intervals.json", intervals)
        builtins.print(message, *args, **kw)

    driver.print = logged
    started = perf_counter()
    dest = driver.main()
    elapsed = perf_counter() - started
    assert len(intervals) == len(driver.FREQUENCIES_GHZ)
    obs.finish()
    write(
        out / "runner.json",
        dict(
            driver_seconds=elapsed, output=dest, pid=os.getpid(), mem=proc.memory_info()._asdict()
        ),
    )


if __name__ == "__main__":
    main()
