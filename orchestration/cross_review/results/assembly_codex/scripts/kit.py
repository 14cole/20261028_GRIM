"""Shared by the scripts that repeat Codex's findings on the Assembly tab. First argument of each script: CHECKOUT.
Start: OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHON -W ignore SCRIPT CHECKOUT"""
import contextlib, io, json, os, shutil, sys, tempfile
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.datasets.grid import RcsGrid
EXAMPLE = TREE/'GRIM_Backend/assembly/example'
ROOM = tempfile.TemporaryDirectory(); WORK = Path(ROOM.name)
db = lambda x: 20*np.log10(np.maximum(np.abs(x), 1e-300))


def field(path):
    """{polarization: complex field [azimuth, elevation, frequency]} with the axes."""
    g = RcsGrid.load(str(path)); return {str(p): np.asarray(g.rcs)[..., i] for i, p in enumerate(g.polarizations)}, np.asarray(g.azimuths, float), np.asarray(g.elevations, float), np.asarray(g.frequencies, float)


def edited(source, target, **change):
    """a copy of a .grim file with some of its arrays replaced; `change` holds arrays, or functions of the old array"""
    with np.load(source, allow_pickle=False) as held: data = {k: held[k] for k in held.files}
    for k, v in change.items(): data[k] = v(data[k]) if callable(v) else v
    with open(target, 'wb') as out: np.savez(out, **data)
    return target


def built(vehicle, name='out'):
    """(result, parts alone, notes) of a build"""
    with contextlib.redirect_stdout(io.StringIO()): result = vehicle.build(WORK/f'{name}.grim')
    return result


def example(**more): return Vehicle(EXAMPLE/'rocket.grim', EXAMPLE/'rocket.stl', **more)
