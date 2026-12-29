"""Fixed PEC sphere benchmark. No input geometry or model tuning."""
import os
import sys
from pathlib import Path
import csv
import json
import time
from tempfile import TemporaryDirectory
import threading

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import numpy as np
import psutil
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
from GRIM_Backend.tests.test_assembly_features import write_stl
from GRIM_Backend.datasets.grid import RcsGrid

RADII_MM = [3, 8, 25, 100]
FREQ = [1, 3, 5, 10]
AZ = list(range(0, 360, 15))
EL = [0, 21]


def sphere(n, mm):
    t = np.linspace(0, np.pi, n+1)
    r = np.sin(t)
    r[[0, -1]] = 0
    return round_mesh(np.column_stack((r, np.cos(t))) * (mm/1000), 2*n)


def memory(stop, samples):
    job = psutil.Process()
    while not stop.is_set():
        total = 0
        for child in [job] + job.children(recursive=True):
            try:
                total += child.memory_info().rss
            except psutil.NoSuchProcess:
                pass
        samples.append(total)
        stop.wait(0.025)


def solve(path, ghost):
    samples, stop = [], threading.Event()
    thread = threading.Thread(target=memory, args=(stop, samples))
    thread.start()
    try:
        start = time.perf_counter()
        result = estimate_body_from_mesh(path, units="meters", output_grim=path.with_suffix(".grim"),
                                         frequencies_ghz=FREQ, azimuths_deg=AZ, elevations_deg=EL,
                                         round_body=ghost)
        elapsed = time.perf_counter()-start
    finally:
        stop.set()
        thread.join()
    grid = RcsGrid.load(result["output"])
    for axis, expected in zip([grid.azimuths, grid.elevations, grid.frequencies], [AZ, EL, FREQ]):
        np.testing.assert_array_equal(axis, expected)
    channels = [list(grid.polarizations).index(p) for p in ["VV", "HH"]]
    levels = 10*np.log10(np.asarray(grid.rcs_power, float)[..., channels])
    if not np.isfinite(levels).all():
        raise ValueError("Nonfinite co-polar levels")
    return levels, dict(seconds=round(elapsed, 3), peak_MiB=round(max(samples)/2**20, 2),
                        warnings=result['warnings'])


def main():
    with TemporaryDirectory() as tmp, (HERE/'raw.csv').open('w', newline='') as stream:
        out = csv.writer(stream, lineterminator='\n')
        out.writerow(['radius_mm','triangles','GHz','az_deg','el_deg','pol','PO_dBsm','GHOST_option_dBsm'])
        timing = []
        for mm in RADII_MM:
            for n in [16, 32]:
                path = Path(tmp)/f"sphere_{mm}_{n}.stl"
                mesh = sphere(n, mm)
                write_stl(path, mesh)
                po, a = solve(path, False)
                hybrid, b = solve(path, True)
                timing.append(dict(radius_mm=mm, triangles=len(mesh), PO=a, GHOST_option=b))
                print(mm, len(mesh), a["seconds"], b["seconds"], flush=True)
                (HERE/'costs.json').write_text(json.dumps(timing, indent=2)+'\n')
                for i, j, k, h in np.ndindex(po.shape):
                    out.writerow([mm,len(mesh),FREQ[k],AZ[i],EL[j],['VV','HH'][h],
                                  f'{po[i,j,k,h]:.10f}',f'{hybrid[i,j,k,h]:.10f}'])
                stream.flush()
    from score import report
    report()


if __name__ == "__main__":
    main()
