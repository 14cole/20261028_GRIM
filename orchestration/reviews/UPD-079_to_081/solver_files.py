"""UPD-079 and 080 with files that GRIM's own solvers computed twice, once from 0 to 355 degrees and once from -180 to 175.

    solver_files.py CHECKOUT

The fields at 350 and at -10 degrees come from two separate computations, so they differ in the last digits, most of all where the body returns next to
nothing. Join must take them as one look all the same (72 azimuths); if it doesn't, the file has directions twice. Bodies with deep nulls and with a
cross-polarized channel that is zero but for rounding are among them. Overlap must give the same numbers for both, and their difference must vanish.
"""
import sys
import tempfile
import warnings
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / 'tools/GHOST')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.operations import operation_notes
from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh

warnings.simplefilter('ignore')
work, wrong = Path(tempfile.mkdtemp()), 0
TURN, HALF = np.arange(0., 360., 5.), np.arange(-180., 180., 5.)
QUADS = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 4, 7, 3]]


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def write_stl(path, triangles):
    with open(path, 'w') as out:
        out.write('solid s\n')
        for t in triangles:
            out.write('facet normal 0 0 0\nouter loop\n' + ''.join('vertex %.9g %.9g %.9g\n' % tuple(p) for p in t) + 'endloop\nendfacet\n')
        out.write('endsolid s\n')


def box(size, turn=0.):
    corners = np.array([[x, y, z] for z in (-.5, .5) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]) * size
    c, s = np.cos(np.deg2rad(turn)), np.sin(np.deg2rad(turn))
    corners = corners @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]])
    return np.array([[corners[q[i]] for i in tri] for q in QUADS for tri in ((0, 1, 2), (0, 2, 3))])


(work / 'ram.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n12e9,140,160\n')
write_stl(work / 'box.stl', box((.4, 1., .2))); write_stl(work / 'turned.stl', box((.3, .9, .15), 17.)); write_stl(work / 'plate.stl', box((.5, .5, .002)))
stairs = np.concatenate([box((.4, 1., .2)), box((.2, .4, .2)) + [0., .1, .2]])
write_stl(work / 'stairs.stl', stairs)


def compare(name, one, other, looks=72):
    """Join and Overlap of the two files, in both orders, with the largest and the smallest level for the eye."""
    level = 10 * np.log10(np.maximum(one.power, 1e-40))
    differ = np.nanmax(np.abs(one.align_to(other, mode='intersect').rcs - other.rcs)) / np.nanmax(np.abs(other.rcs))
    about = f'{name}: {level.min():.0f} to {level.max():.0f} dB, the two computations differ by {differ:.1g} of the peak'
    for first, second in ((one, other), (other, one)):
        joined = RcsGrid.join_many(first, second)
        notes = ' | '.join(operation_notes(joined))
        say(len(joined.azimuths) == looks and 'were matched' in notes, f'{about}: joined to {len(joined.azimuths)} azimuths: {notes}')
        a, b = RcsGrid.overlap_many(first, second)
        rest = np.nanmax(np.abs(a.coherent_subtract(b).rcs)) / np.nanmax(np.abs(a.rcs))
        say(len(a.azimuths) == len(b.azimuths) == looks and rest < 1e-5, f'{name}: Overlap keeps {len(a.azimuths)} azimuths, their difference is {rest:.1g} of the peak')


for name, mesh, options in (('metal box', 'box.stl', {}), ('box at 17 degrees', 'turned.stl', {}), ('thin plate', 'plate.stl', {}), ('coated box', 'box.stl', dict(coating=str(work / 'ram.csv'))),
                            ('two boxes with a corner', 'stairs.stl', {})):
    pair = []
    for number, looks in enumerate((TURN, HALF)):
        file = work / f'{name} {number}.grim'
        estimate_body_from_mesh(str(work / mesh), units='meters', output_grim=str(file), frequencies_ghz=(3., 6., 10.), azimuths_deg=tuple(looks), elevations_deg=(0., 20.), **options)
        pair.append(RcsGrid.load(str(file)))
    compare(f'PO Solver, {name} ({pair[0].storage_kind}, {" ".join(pair[0].polarizations)})', *pair)

# Files of GHOST 2-D: the field at -10 degrees has a right-hand side of its own. A wedge with a round back, and a dielectric plate on edge.
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

back = [(.05 + .05 * np.cos(a), .05 * np.sin(a)) for a in np.linspace(np.pi / 2, -np.pi / 2, 13)]
wedge = [(-.2, 0.), *back, (-.2, 0.)]
plate = [(-.1, -.004), (-.1, .004), (.1, .004), (.1, -.004), (-.1, -.004)]
for name, points, properties, materials in (('metal wedge', wedge, 'properties: 2 0 0 0 0', ''), ('dielectric plate', plate, 'properties: 3 0 0 1 0', 'Dielectrics:\n1 3.0 -0.05 1.0 0.0')):
    text = '\n'.join(['Title: t', 'Segment: body', properties, *(' '.join(f'{v:.15g}' for v in (*a, *b)) for a, b in zip(points, points[1:])), 'IBCS_Resistances:', '', *(materials.splitlines() or ['Dielectrics:']), ''])
    pair = []
    for number, looks in enumerate((TURN, HALF)):
        try:
            title, segments, ibcs, dielectrics = parse_geometry(text)
            result = solve_monostatic_rcs_2d(build_geometry_snapshot(title, segments, ibcs, dielectrics), [3., 6.], looks.tolist(), geometry_units='meters')
        except Exception as error:
            say(False, f'GHOST 2-D, {name}: {type(error).__name__}: {error}'[:300]); break
        pair.append(RcsGrid.load(export_result_to_grim(result, str(work / f'{name} {number}.grim'))[0]))
    if len(pair) == 2:
        compare(f'GHOST 2-D, {name} ({pair[0].storage_kind}, {" ".join(pair[0].polarizations)})', *pair)
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
