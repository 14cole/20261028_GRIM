"""Is VH/HV still right after two steps, when the files store V in opposite directions?

    cross_pol_chains.py CHECKOUT

The same field stands in a conic file, made by GRIM's own conversion (V up), and in a solver file (V down). Every result of a first
step is compared with a file that must equal it: the difference has to be 0, whatever direction the result has. A few seconds.
"""
import sys
import tempfile
import tracemalloc
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
warnings.simplefilter("ignore")
import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from GRIM_Backend.datasets.transforms import coherent_divide, join_datasets, stitch_datasets

CHANNELS, SIGNS = ["VV", "HH", "VH", "HV"], np.array([1, 1, -1, -1])
AZIMUTH, UNITS = np.arange(0.0, 360.0, 10.0), dict(azimuth="deg", elevation="deg", frequency="GHz")
bad = 0


def field(seed, shape=(36, 1, 3, 4)):
    return np.random.default_rng(seed).normal(size=(*shape, 2)) @ [1.0, 1.0j]


def conic(samples):
    grid = RcsGrid(AZIMUTH, [0.0], [9.0, 10.0, 11.0], CHANNELS, rcs=samples, units=dict(UNITS), extra={"time_convention": "exp(+jwt)"})
    return grid.convert_wedge_to_conic().axis_crop(polarizations=CHANNELS)


def solver(grid):
    """The file a solver writes for the same field."""
    return RcsGrid(grid.azimuths, grid.elevations, grid.frequencies, CHANNELS, rcs=np.asarray(grid.rcs) * SIGNS, units=dict(UNITS),
                   extra={"time_convention": "exp(+jwt)", "polarization_basis": "earth V/H"})


def same(title, result, *equals):
    """``result`` minus each file that holds the same field."""
    global bad
    result, off = result.axis_crop(polarizations=CHANNELS), []
    for other in equals:
        difference = np.abs(np.asarray(result.coherent_subtract(other).rcs)).max((0, 1, 2))
        off.append(difference.max())
    good = max(off) < 1e-5
    bad += not good
    print(f"{'right' if good else 'WRONG'}  {title}: " + ", ".join(f"{value:.2g}" for value in off))


up, up_other = conic(field(1)), conic(field(2))
down, down_other = solver(up), solver(up_other)
only = lambda grid, *names: grid.axis_crop(polarizations=list(names))
print("largest difference to the conic file, to the solver file")
same("sum of the two, halved by a second sum", up.coherent_add(down).coherent_subtract(up), up, down)
for name, first, second in (("conic VV/HH, solver VH/HV", up, down), ("solver VV/HH, conic VH/HV", down, up)):
    same(f"Join: {name}", join_datasets(only(first, "VV", "HH"), only(second, "VH", "HV")), up, down)
    same(f"Join: {name}, the other order", join_datasets(only(second, "VH", "HV"), only(first, "VV", "HH")), up, down)
    for policy in ("priority-first", "coherent-mean"):
        same(f"Merge, {policy}: {name}, VV and HH in both", stitch_datasets(only(first, "VV", "HH"), second, policy=policy), up, down)
with tempfile.TemporaryDirectory() as folder:
    path = str(Path(folder, "joined.grim"))
    join_datasets(only(up, "VV", "HH"), only(down, "VH", "HV")).save(path)
    same("Join: conic VV/HH, solver VH/HV, saved and loaded", RcsGrid.load(path), up, down)
same("Coherent ÷: the ratio of two conic files", coherent_divide(up, up_other), coherent_divide(up, up_other), coherent_divide(down, down_other))
system = field(3)
measured, plate = conic(field(4) * system), conic(field(4))
# The plate's exact field comes from a solver, everything measured is conic.
same("Range Cal with a solver's exact plate", conic(field(5) * system).range_calibrate(measured, solver(plate), 0.0),
     conic(field(5) * system).range_calibrate(measured, plate, 0.0), solver(conic(field(5) * system).range_calibrate(measured, plate, 0.0)))
powers = [RcsGrid(g.azimuths, g.elevations, g.frequencies + shift, CHANNELS, rcs_power=np.abs(g.rcs) ** 2, units=dict(UNITS),
                  extra={"polarization_basis": basis}) for g, shift, basis in ((up, 0, "grim_conic_spherical_vh_v1"), (down, 5, "earth V/H"))]
told = [note for note in operation_notes(join_datasets(*powers)) if "sign" in note]
bad += bool(told)
print(f"{'WRONG  Join of files without phase says' if told else 'right  Join of files without phase says nothing about a sign'} {told or ''}")

big = RcsGrid(np.arange(360.0), [0.0], np.linspace(8, 12, 801), CHANNELS, rcs=field(6, (360, 1, 801, 4)).astype("c8"), units=dict(UNITS),
              extra={"polarization_basis": "earth V/H"})
others = [RcsGrid(big.azimuths, big.elevations, big.frequencies, CHANNELS, rcs=np.asarray(big.rcs) * SIGNS.astype("f4"), units=dict(UNITS),
                  extra={"polarization_basis": "grim_conic_spherical_vh_v1"}) for _ in range(6)]
tracemalloc.start()
big.coherent_add_many(*others)
print(f"Coherent + of one file and six with the other direction: {tracemalloc.get_traced_memory()[1] / np.asarray(big.rcs).nbytes:.1f} files of extra memory at the peak (result: 1)")
print("ALL RIGHT" if not bad else f"{bad} WRONG")
sys.exit(bool(bad))
