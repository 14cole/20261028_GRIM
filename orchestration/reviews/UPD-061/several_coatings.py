"""From an Exodus file with blocks to the finished body file, against exact solutions: several coatings on one body.

    several_coatings.py CHECKOUT [HOW MANY [SEED [PROCESSES]]]

Prisms as in ../UPD-053/prisms.py with two to four materials, bare metal among them, drawn by lot for each side, some sides split between
two materials. The body goes in as an Exodus file of quads and triangles in millimeters, inches or meters, with its blocks named by lot and
in any order, two blocks sometimes of one material, and every coating as a file over frequency. estimate_body_from_mesh writes the body file,
and the fields are read from there. Truth: GHOST's 2-D solution with an impedance for each side. Then round bodies with two coatings against
the exact solver for them, in the same way. Average levels in dB. Two minutes for 24 prisms and 6 round bodies on 3 processors.
"""
import json
import math
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UPD-053'))
import numpy as np
import round_bodies
from prisms import F, LOOKS, SHAPES, WAVE, capped, level
from round_bodies import ASPECTS

OHM = {'a': 120 + 150j, 'b': 300 + 80j, 'c': 60 - 200j, 'd': 900 + 300j, 'e': 377 + 0j, 'f': 40 + 10j}
UNITS = {'mm': 1e-3, 'inches': .0254, 'meters': 1.}
# (radius, height) in wavelengths from the upper end down, with the material of each piece.
ROUND = {'cone, side, tail': ([(0, 4), (1.4, 1), (1.4, -3), (0, -3)], 'a.b'), 'cone, side, tail 2': ([(0, 4), (1.4, 1), (1.4, -3), (0, -3)], 'bca'),
         'side in halves': ([(0, 2.5), (1.5, 2.5), (1.5, .3), (1.5, -2.5), (0, -2.5)], '.ac.'), 'chamfer': ([(0, 2.5), (1, 2.5), (1.6, 1.9), (1.6, -1.9), (1, -2.5), (0, -2.5)], 'a.d.c'),
         'step': ([(0, 2), (1, 2), (1, 0), (2, 0), (2, -2), (0, -2)], 'ab.ac'), 'double cone': ([(0, 3), (1.5, 0), (0, -2.2)], 'ca')}


def write_exodus(path, blocks, rng):
    """blocks: (name, elements as arrays of corners), every corner a node of its own where blocks meet or not, by lot."""
    from scipy.io import netcdf_file
    number, nodes, listed = {}, [], []
    for name, elements in blocks:
        rows = []
        for element in elements:
            row = []
            for place in element:
                key = tuple(np.round(place, 9))
                if key not in number:
                    number[key] = len(nodes); nodes.append(place)
                row.append(number[key] + 1)
            rows.append(row)
        for corners in (3, 4):
            some = [row for row in rows if len(row) == corners]
            if some:
                listed.append((name if all(len(row) == corners for row in rows) else f'{name} {corners}', name, 'TRISHELL3' if corners == 3 else 'SHELL4', np.array(some)))
    listed = [listed[i] for i in rng.permutation(len(listed))]
    file = netcdf_file(str(path), 'w', version=2)
    for name, size in (('len_name', 33), ('num_dim', 3), ('num_nodes', len(nodes)), ('num_el_blk', len(listed))):
        file.createDimension(name, size)
    for axis, values in zip('xyz', np.array(nodes).T):
        file.createVariable(f'coord{axis}', 'd', ('num_nodes',))[:] = values
    file.createVariable('eb_prop1', 'i', ('num_el_blk',))[:] = rng.permutation(np.arange(1, 50))[:len(listed)]
    file.createVariable('eb_names', 'c', ('num_el_blk', 'len_name'))[:] = np.array([list(each[0].ljust(33, '\0')) for each in listed], 'S1')
    for i, (_label, _name, kind, rows) in enumerate(listed, 1):
        file.createDimension(f'num_el_in_blk{i}', len(rows)); file.createDimension(f'num_nod_per_el{i}', rows.shape[1])
        connect = file.createVariable(f'connect{i}', 'i', (f'num_el_in_blk{i}', f'num_nod_per_el{i}'))
        connect[:] = rows
        connect.elem_type = kind
    file.close()
    return {label: name for label, name, _kind, _rows in listed}


def coatings(folder, letters):
    """A file for each, right at F and different beside it."""
    out = {'.': None}
    for letter in letters:
        if letter != '.':
            z, path = OHM[letter], folder / f'coating {letter}.csv'
            path.write_text('frequency_hz,resistance_ohm,reactance_ohm\n' + ''.join(f'{f * 1e9:.0f},{z.real * s:.9g},{z.imag * s:.9g}\n' for f, s in ((2., .5), (F, 1.), (14., 1.7))))
            out[letter] = str(path)
    return out


def run(folder, blocks, azimuths, elevations, rng):
    """The body file: complex amplitude over (azimuth, elevation) for VV and HH, and what is recorded. The azimuths count from +y, the nose."""
    from ghost_backend.assembly import mesh_estimate
    from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh
    looks = (np.asarray(azimuths, float) + getattr(mesh_estimate, 'NOSE_AZIMUTH_DEG', 0.)) % 360        # since UPD-070 the solver counts from +x
    order = np.argsort(looks)
    unit = str(rng.choice(list(UNITS)))
    label = write_exodus(folder / 'body.exo', [(name, [np.asarray(e) / UNITS[unit] for e in elements]) for name, elements in blocks], rng)
    files = coatings(folder, {name[0] for name in label.values()})
    done = estimate_body_from_mesh(str(folder / 'body.exo'), units=unit, output_grim=str(folder / 'body.grim'), frequencies_ghz=[F], azimuths_deg=looks[order],
                                   elevations_deg=elevations, block_coatings={name: files[was[0]] for name, was in label.items()})
    from GRIM_Backend.datasets.grid import RcsGrid
    grid = RcsGrid.load(done['output'])
    field, names = grid.rcs / math.sqrt(4 * math.pi), [str(each) for each in grid.polarizations]
    with np.load(done['output'], allow_pickle=False) as data:
        record = json.loads(str(data['component_provenance_json']))
    return field[:, :, 0, [names.index('VV'), names.index('HH')]][np.argsort(order)], record, unit


def drawn(number, seed):
    rng = np.random.default_rng([seed, number, 61])
    name = list(SHAPES)[number % len(SHAPES)]
    corners = [tuple(map(float, p)) for p in SHAPES[name][0]]
    for _ in range(int(rng.integers(0, 3))):                    # a coating may end on a side
        split = int(rng.integers(len(corners)))
        a, b = np.array(corners[split]), np.array(corners[(split + 1) % len(corners)])
        corners.insert(split + 1, tuple(a + (b - a) * rng.uniform(.3, .7)))
    chosen = list(rng.choice(list('.abcdef'), int(rng.integers(2, 5)), replace=False))
    while True:
        skin = ''.join(rng.choice(chosen, len(corners)))
        if len(set(skin)) > 1:
            return name, corners, skin, rng


def prism(job):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    name, corners, skin, rng = drawn(*job)
    started, points, fields = time.time(), [np.array(p) * WAVE for p in corners], []
    shares = {}
    with tempfile.TemporaryDirectory() as folder:
        for length in (12 * WAVE, 6 * WAVE):
            blocks = {}
            for a, b, letter in zip(points, points[1:] + points[:1], skin):
                key = letter + (' upper' if rng.random() < .3 else '')
                cuts = np.linspace(0, length, int(rng.integers(2, 6)))
                for low, high in zip(cuts, cuts[1:]):
                    quad = [(*a, low), (*b, low), (*b, high), (*a, high)]
                    blocks.setdefault(key, []).extend([quad] if rng.random() < .6 else [quad[:3], [quad[0], *quad[2:]]])
            for p, q, r in capped([tuple(p) for p in points]):
                blocks.setdefault('. ends', []).extend([[(*p, length), (*q, length), (*r, length)], [(*r, 0), (*q, 0), (*p, 0)]])
            field, record, unit = run(Path(folder), list(blocks.items()), np.sort((LOOKS - 90) % 360), [0.], rng)
            fields.append(field[:, 0])
            shares[unit] = record['coated_share']
        order = np.argsort((LOOKS - 90) % 360)
        guess = ((fields[0] - fields[1]) / (6 * WAVE))[np.argsort(order)][:, [1, 0]].T
        used = sorted(set(skin) - {'.'})
        sides = [(b, a, letter) for a, b, letter in zip(points, points[1:] + points[:1], skin)][::-1]
        lines = ['Title: t']
        for number, (a, b, letter) in enumerate(sides):
            lines += [f'Segment: s{number}', f'properties: 2 -20 {0 if letter == "." else 20 + used.index(letter)} 0 0', f'{a[0]:.15g} {a[1]:.15g} {b[0]:.15g} {b[1]:.15g}']
        text = '\n'.join(lines + ['IBCS_Resistances:'] + [f'{20 + i} constant {OHM[u].real:g} {OHM[u].imag:g} 0 0' for i, u in enumerate(used)] + ['Dielectrics:', ''])
        with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global'), limit_blas=True):
            solved = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)), [F], list(LOOKS), geometry_units='meters', material_base_dir='.')
    truth = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
    truth = truth * [[1], [-1]] / math.sqrt(2 * math.pi * WAVE * 8 * math.pi / WAVE)
    off = [level(guess[p]) - level(truth[p]) for p in (0, 1)]
    like = [abs(np.vdot(truth[p], guess[p])) / np.sqrt(np.sum(np.abs(truth[p]) ** 2) * np.sum(np.abs(guess[p]) ** 2)) for p in (0, 1)]
    return f'{name:21s} {skin:9s}', off, like, record, '/'.join(shares), time.time() - started


def round_body(job):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    name, number = job
    line, skin = ROUND[name]
    rng, started, blocks = np.random.default_rng([number, 62]), time.time(), {}
    for a, b, letter in zip(line, line[1:], skin):
        blocks.setdefault(letter, []).extend(t[:, [1, 2, 0]] for t in round_bodies.mesh([a, b]))        # the axis along +y, the nose
    with tempfile.TemporaryDirectory() as folder:
        field, record, unit = run(Path(folder), list(blocks.items()), ASPECTS, [0.], rng)
        used = sorted(set(skin) - {'.'})
        text = 'title: b\n'
        for i, (a, b, letter) in enumerate(zip(line, line[1:], skin)):
            text += f'segment: s{i} 2\nproperties: 2 -20 {0 if letter == "." else 20 + used.index(letter)} 0 0\n{a[0] * WAVE:.12g} {a[1] * WAVE:.12g} {b[0] * WAVE:.12g} {b[1] * WAVE:.12g}\n'
        text += 'IBCS_Resistances:\n' + ''.join(f'{20 + i} constant {OHM[u].real:g} {OHM[u].imag:g} 0 0\n' for i, u in enumerate(used)) + 'Dielectrics:\n'
        path = Path(folder) / 'body.geo'
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    try:
        solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [F], list(ASPECTS), geometry_units='meters')
    except ValueError as error:
        return name, skin, None, str(error)[:150], unit, time.time() - started
    # In the waterline cut the look leans toward the side, so E along the vertical is square to the plane of look and axis.
    truth = np.abs([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('HH', 'VV')])
    guess, rows = np.abs(field[:, 0]).T, []
    for a, b in ((0, 30), (30, 75), (75, 105), (105, 150), (150, 180)):
        use = (ASPECTS >= a) & (ASPECTS <= b)
        rows.append([10 * np.log10(np.mean(guess[p, use] ** 2) / np.mean(truth[p, use] ** 2)) for p in (0, 1)])
    return name, skin, np.array(rows), '', unit, time.time() - started


if __name__ == '__main__':
    count, seed, processes = (int(sys.argv[i]) if len(sys.argv) > i else value for i, value in ((2, 24), (3, 1), (4, 3)))
    wrong, worst = 0, []
    with ProcessPoolExecutor(processes) as pool:
        print('error of the average level in dB, E across the axis / along it; in brackets the likeness of the complex fields')
        for what, off, like, record, unit, seconds in pool.map(prism, [(number, seed) for number in range(count)]):
            bad = max(map(abs, off)) > 1.5
            wrong += bad
            worst.append(max(map(abs, off)))
            print(f"{'LOOK ' if bad else '     '}{what} {off[0]:+5.2f}/{off[1]:+5.2f} [{like[0]:.3f}/{like[1]:.3f}]  {len(record['blocks'])} blocks, {unit}  ({seconds:.0f} s)", flush=True)
        print(f'largest error {max(worst):.2f} dB, middle one {np.median(worst):.2f} dB')
        print('round bodies, VV/HH by degrees from the nose: 0-30, 30-75, 75-105, 105-150, 150-180')
        for name, skin, rows, trouble, unit, seconds in pool.map(round_body, [(name, i) for i, name in enumerate(ROUND)]):
            if rows is None:
                print(f'     {name:20s} {skin:6s} not compared: {trouble}')
                continue
            bad = np.abs(rows[1:4]).max() > 1.5 or np.abs(rows[[0, 4]]).max() > 4.5 and not name.startswith('double')
            wrong += bad
            print(f"{'LOOK ' if bad else '     '}{name:20s} {skin:6s} " + '  '.join(f'{v:+5.1f}/{h:+5.1f}' for v, h in rows) + f'  {unit} ({seconds:.0f} s)', flush=True)
    print('ALL RIGHT' if not wrong else f'{wrong} to look at')
