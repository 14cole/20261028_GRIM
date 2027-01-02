"""GHOST in two dimensions: solved fields, the Geometry, Solver and Line Expansion pages and the run scripts.

Truth comes from this file: the exact series of layered cylinders, reciprocity,
energy conservation and the closed form of a straight wire of finite length.
"""
from probe_kit import Probe, point_targets

p = Probe('ghost2d', paths=('tools/GHOST',))

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from scipy import special

from ghost_backend.execution.options import execution_scope, validate_options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from GRIM_Backend.datasets.grid import RcsGrid

os.environ['SLURM_CPUS_PER_TASK'] = '1'     # GHOST takes every processor it finds; one gives the same run on any machine
C0, ETA0, INCH = 299792458.0, 376.730313668, .0254
POLS = ('VV', 'HH')     # VV is TE (H along the cylinder), HH is TM (E along it)
BACKEND = p.tree / 'tools/GHOST/ghost_backend'
EXAMPLES = BACKEND / 'geometry/geometries/material_examples'
MODELS = p.work / 'models'
MODELS.mkdir()


# --- independent truth ------------------------------------------------------
def cylinder(f_ghz, pol, core, layers=(), turn=(0.,), modes=30):
    """Exact amplitude B of a round cylinder, sigma = |B|^2 / 4k, `turn` degrees away from backscatter.

    core is (radius, surface ohms) or (radius, eps, mu). Each layer around it is
    (outer radius, eps, mu) or ('sheet', ohms). u is the field along the axis and
    v its radial slope divided by mu (HH) or eps (VV), both continuous.
    """
    k0 = 2 * np.pi * f_ghz * 1e9 / C0
    n = np.arange(modes + 1)
    zeros, ones = np.zeros(modes + 1, complex), np.ones(modes + 1, complex)

    def medium(eps, mu):
        return k0 * np.sqrt(complex(eps) * complex(mu)), complex(mu if pol == 'HH' else eps)

    r = core[0]
    if len(core) == 3:
        k, zeta = medium(*core[1:])
        u, v = special.jv(n, k * r), k / zeta * special.jvp(n, k * r)
    elif core[1] == 0:
        u, v = (zeros, ones) if pol == 'HH' else (ones, zeros)
    else:
        u, v = ones, 1j * k0 * (ETA0 / core[1] if pol == 'HH' else core[1] / ETA0) * ones
    for layer in layers:
        if layer[0] == 'sheet':
            if pol == 'HH':
                v = v + 1j * k0 * ETA0 / layer[1] * u
            else:
                u = u + v * ETA0 / (1j * k0 * layer[1])
            continue
        k, zeta = medium(*layer[1:])
        x, w = k * r, v * zeta / k
        a = (u * special.yvp(n, x) - w * special.yv(n, x)) * np.pi * x / 2
        b = (w * special.jv(n, x) - u * special.jvp(n, x)) * np.pi * x / 2
        r, x = layer[0], k * layer[0]
        u = a * special.jv(n, x) + b * special.yv(n, x)
        v = k / zeta * (a * special.jvp(n, x) + b * special.yvp(n, x))
    x = k0 * r
    a = -(k0 * special.jvp(n, x) * u - special.jv(n, x) * v) / (
        k0 * special.h2vp(n, x) * u - special.hankel2(n, x) * v)
    weight = np.where(n == 0, 1, 2) * (-1.) ** n
    return -4j * np.cos(np.radians(np.asarray(turn, float))[..., None] * n) @ (weight * np.nan_to_num(a))


def moved(f_ghz, center, inc, obs):
    """Phase of an amplitude whose body sits at `center` instead of the origin."""
    k = 2 * np.pi * f_ghz * 1e9 / C0
    a, b = np.radians(np.asarray(inc, float)), np.radians(np.asarray(obs, float))
    return np.exp(1j * k * (center[0] * (np.cos(a) + np.cos(b)) + center[1] * (np.sin(a) + np.sin(b))))


def dbke(amplitude):
    """Scattering width in dBke, 10 log10(k sigma) with sigma = |B|^2 / 4k."""
    return 10 * np.log10(np.abs(amplitude) ** 2 / 4)


def worst(got, want):
    """Largest error relative to the peak of each polarization (first axis)."""
    got, want = np.asarray(got), np.asarray(want)
    rest = tuple(range(1, want.ndim))
    return float(np.max(np.abs(got - want).max(axis=rest) / np.abs(want).max(axis=rest)))


# --- geometry files ---------------------------------------------------------
def outline(points):
    """The .geo lines of a closed polygon, clockwise so that normals point outward."""
    q = np.asarray(points, float)
    turn = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    q = q[::-1] if turn > 0 else q
    return '\n'.join('%.12g %.12g %.12g %.12g' % (*a, *b) for a, b in zip(q, np.roll(q, -1, axis=0)))


def ring(radius, sides, center=(0., 0.)):
    """A regular polygon with the circle's area."""
    step = 2 * np.pi / sides
    corner = radius * np.sqrt(step / np.sin(step))
    t = (np.arange(sides) + .5) * step
    return outline(np.column_stack((center[0] + corner * np.cos(t), center[1] + corner * np.sin(t))))


def write_geo(name, segments, impedances=(), dielectrics=()):
    """Write a .geo file from (segment name, properties, coordinates) and return its path."""
    lines = [f'Title: {name}']
    for label, properties, body in segments:
        lines += [f'Segment: {label}', f'properties: {properties}', body]
    lines += ['IBCS_Resistances:', *impedances, 'Dielectrics:', *dielectrics]
    path = MODELS / (name.replace(' ', '_') + '.geo')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return path


# --- the solver called directly ---------------------------------------------
def monostatic(path, f_ghz, angles, backend='dense', order=1):
    snapshot, folder = load_geometry_snapshot(path, {})
    with execution_scope(validate_options(dict(factorization=backend, basis_order=order))):
        return solver.solve_monostatic_rcs_2d(snapshot, [f_ghz], list(angles), 'meters', folder)


def amplitudes(result):
    """Complex amplitude B shaped (polarization, sample) in the solver's sample order."""
    rows = result['co_solved_samples']
    return np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows[pol]] for pol in POLS])


def bistatic(path, f_ghz, incidence, observation, order=1):
    """Amplitude shaped (polarization, incidence, observation)."""
    snapshot, folder = load_geometry_snapshot(path, {})
    with execution_scope(validate_options(dict(factorization='dense', basis_order=order))):
        result = solver.solve_bistatic_rcs_2d(snapshot, [f_ghz], list(incidence), list(observation), 'meters', folder)
    field = np.zeros((2, len(incidence), len(observation)), complex)
    for i, pol in enumerate(POLS):
        for r in result['co_solved_samples'][pol]:
            place = i, list(incidence).index(r['theta_inc_deg']), list(observation).index(r['theta_scat_deg'])
            field[place] = complex(r['rcs_amp_real'], r['rcs_amp_imag'])
    return field


def saved_amplitudes(grid, f_ghz):
    """Amplitude B shaped (polarization, azimuth) from a 2-D .grim, which holds B / sqrt(4k)."""
    channels = [list(grid.polarizations).index(pol) for pol in POLS]
    return grid.rcs[:, 0, list(grid.frequencies).index(f_ghz), channels].T * np.sqrt(8 * np.pi * f_ghz * 1e9 / C0)


IMPEDANCES = ['1 constant 120 -40 0 0', '2 constant 60 -20 0 0', '3 constant 150 -90 0 0', '4 thin_dielectric 0.001 3']
DIELECTRICS = ['1 3.0 -0.2 1.2 -0.1', '2 2.0 -0.02 1.0 0.0', '3 3.0 -0.05 1.0 0']
R, SIDES, CENTER = .05, 48, (.03, -.05)     # meters; off center so that phase and angle conventions show
SHELL = (R, 3 - .2j, 1.2 - .1j)
ROUND = {   # name: segments as (name, properties, radius), then the arguments of cylinder()
    'type 1 sheet': ([('card 1', '1 0 3 0 0', R)], (R, 1, 1), [('sheet', 150 - 90j)]),
    'type 1 thin layer': ([('foil 1', '1 0 4 0 0', R)], (R - .0005, 1, 1), [(R + .0005, 3 - .05j, 1)]),
    'type 2 conductor': ([('skin 2', '2 0 0 0 0', R)], (R, 0), []),
    'type 2 impedance': ([('skin 2', '2 0 1 0 0', R)], (R, 120 - 40j), []),
    'type 3 dielectric': ([('skin 3', '3 0 0 1 0', R)], SHELL, []),
    'type 4 on conductor': ([('skin 3', '3 0 0 1 0', R), ('core 4', '4 0 0 1 0', .7 * R)], (.7 * R, 0), [SHELL]),
    'type 4 on impedance': ([('skin 3', '3 0 0 1 0', R), ('core 4', '4 0 2 1 0', .7 * R)], (.7 * R, 60 - 20j), [SHELL]),
    'type 5 core': ([('skin 3', '3 0 0 1 0', R), ('core 5', '5 0 0 1 2', .6 * R)], (.6 * R, 2 - .02j, 1), [SHELL]),
}

with p.step('cylinders against the exact series'):
    angles = [0., 33., 201.]
    for name, (parts, core, layers) in ROUND.items():
        path = write_geo(name, [(label, props, ring(radius, SIDES, CENTER)) for label, props, radius in parts],
                         IMPEDANCES, DIELECTRICS)
        truth = np.array([cylinder(1., pol, core, layers) for pol in POLS]) * moved(1., CENTER, angles, angles)
        runs = [('dense', 1), ('compressed', 3)]
        if name == 'type 4 on impedance':       # every backend with every order for the richest one
            runs = [(backend, order) for backend in ('dense', 'compressed') for order in (1, 2, 3)]
        if 'thin' in name:                      # refuses higher orders by design, see the material examples
            runs = [('dense', 1), ('compressed', 1)]
        for backend, order in runs:
            case = f'cylinder {name}, {backend} P{order}'
            field = amplitudes(monostatic(path, 1., angles, backend, order))
            p.value(case, field)
            p.check(f'{case} is exact', worst(field, truth) < 2e-3, f'error {worst(field, truth):.1e}')

with p.step('compressed solve with low-rank blocks'):
    # Compressed switches to its hierarchical operator at 1024 unknowns; this ring has two per side.
    path = write_geo('fine dielectric', [('skin 3', '3 0 0 1 0', ring(.1, 520))], (), DIELECTRICS)
    os.environ['GHOST_2D_FMM'] = '0'                # versions with the FMM would take that
    try:
        result = monostatic(path, 2., [0., 70.], 'compressed')
    finally:
        del os.environ['GHOST_2D_FMM']
    field, truth = amplitudes(result), [cylinder(2., pol, (.1, *SHELL[1:]), turn=(0., 0.)) for pol in POLS]
    operators = [row['compressed'] for row in result['metadata']['compressed_factors']]
    p.value('fine dielectric cylinder, compressed', field)
    p.value('fine dielectric cylinder, unknowns', [row['unknowns'] for row in operators])
    p.check('the hierarchical operator compresses', all(row['operator'] == 'hmatrix' and row['max_rank'] > 0 for row in operators),
            [(row['operator'], row['max_rank']) for row in operators])
    p.check('fine dielectric cylinder is exact', worst(field, truth) < 1e-4, f'error {worst(field, truth):.1e}')

if importlib.util.find_spec('ghost_backend.fmm'):
    with p.step('compressed solve with the fast multipole method'):
        result = monostatic(path, 2., [0., 70.], 'compressed')
        operators = [row['compressed'] for row in result['metadata']['compressed_factors']]
        p.value('fine dielectric cylinder, FMM', amplitudes(result))
        p.check('the FMM solves it', all(row['operator'] == 'fmm' for row in operators), [(row['operator'], row.get('fmm_fallback')) for row in operators])
        p.check('fine dielectric cylinder with the FMM is exact', worst(amplitudes(result), truth) < 1e-4, f'error {worst(amplitudes(result), truth):.1e}')

with p.step('material examples'):
    for path in sorted(EXAMPLES.glob('*.geo')):
        fields = []
        for backend, order in (('dense', 1), ('compressed', 1 if 'bridge' in path.stem else 2)):
            case = f'example {path.stem}, {backend} P{order}'
            try:
                fields.append(amplitudes(monostatic(path, 1., [12., 48., 86.], backend, order)))
            except ValueError as refusal:
                p.text(case, refusal)
                continue
            p.value(case, fields[-1])
        if len(fields) == 2:
            p.check(f'example {path.stem}, both solves agree', worst(*fields) < 5e-3, f'{worst(*fields):.1e}')

TRIANGLE = [(-.05, -.03), (.06, -.02), (.01, .05)]      # no symmetry, so reciprocity is a real test
INNER = [(-.02, -.015), (.03, -.01), (.008, .02)]
LOSSLESS = {
    'type 1 reactive card': [('card 1', '1 0 2 0 0', '-.05 -.03 .06 -.02\n.06 -.02 .01 .05')],
    'type 2 conductor': [('skin 2', '2 0 0 0 0', outline(TRIANGLE))],
    'type 2 reactive skin': [('skin 2', '2 0 1 0 0', outline(TRIANGLE))],
    'type 3 dielectric': [('skin 3', '3 0 0 1 0', outline(TRIANGLE))],
    'type 4 coating': [('skin 3', '3 0 0 1 0', outline(TRIANGLE)), ('core 4', '4 0 0 1 0', outline(INNER))],
    'type 5 core': [('skin 3', '3 0 0 1 0', outline(TRIANGLE)), ('core 5', '5 0 0 1 2', outline(INNER))],
}
with p.step('reciprocity and energy conservation'):
    sources, receivers = [20., 140.], np.arange(0., 360., 10.)
    for name, parts in LOSSLESS.items():
        path = write_geo('lossless ' + name, parts, ['1 constant 0 150 0 0', '2 constant 0 -200 0 0'],
                         ['1 2.5 0 1.2 0', '2 5 0 1 0'])
        field = bistatic(path, 1., sources, receivers, order=2)
        p.value(f'bistatic lossless {name}', field)
        there, back = field[:, 0, list(receivers).index(140.)], field[:, 1, list(receivers).index(20.)]
        p.check(f'{name} is reciprocal', np.all(np.abs(there - back) < 1e-3 * np.abs(there)), np.abs(there / back - 1))
        # Optical theorem: the power scattered into all directions is what the forward field takes out.
        forward = np.stack([field[:, i, list(receivers).index(s + 180.)] for i, s in enumerate(sources)], -1)
        scattered = np.mean(np.abs(field) ** 2, axis=-1) / 4
        p.check(f'{name} conserves energy', np.all(np.abs(forward.imag / scattered - 1) < 5e-3), forward.imag / scattered - 1)

with p.step('material tables'):
    from ghost_backend.twod.geometry import MaterialLibrary

    def library(name, content, kind='material'):
        """Flag 7 of a material library, read from a CSV file."""
        (MODELS / name).write_text(content, encoding='utf-8')
        rows = [['7', name]]
        return MaterialLibrary.from_entries(rows if kind == 'impedance' else [], rows if kind == 'material' else [], str(MODELS))

    header = 'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
    table = np.array([[.8, 3.2, -.04, 1.1, -.01], [1., 3.0, -.06, 1.2, -.03], [1.4, 2.8, -.10, 1.0, -.02]])
    plain = library('plain.csv', header + ''.join(f'{f * 1e9:.0f},{a},{b},{c},{d}\n' for f, a, b, c, d in table))
    shuffled = library('shuffled.csv', '\ufeff# coupon 7\nMu Imag, EPS.REAL ,Frequency [GHz],mu-real,Eps_Imag\n\n' + ''.join(
        f'{d}, {a}, {f}, {c}, {b}\n' for f, a, b, c, d in table))
    wanted = [.8, .9, 1., 1.1, 1.3, 1.4]
    media = [np.array([lib.get_medium(7, f) for f in wanted]) for lib in (plain, shuffled)]
    er, ei, mr, mi = (np.interp(wanted, table[:, 0], table[:, i]) for i in range(1, 5))
    truth = np.stack((er + 1j * ei, mr + 1j * mi), -1)
    p.value('material CSV between its rows', media[0])
    p.check('material CSV is interpolated linearly', np.allclose(media[0], truth, rtol=1e-12))
    p.check('column order, case, GHz header and byte order mark do not matter', np.allclose(media[1], truth, rtol=1e-12))
    skin = library('skin.csv', 'Frequency (MHz),Reactance (ohms),Resistance (ohms)\n800,-4,12\n1200,-1,17\n', 'impedance')
    p.check('impedance CSV in MHz', np.isclose(skin.get_impedance(7, .9), 13.25 - 3.25j), skin.get_impedance(7, .9))
    refused = {
        'frequency above the table': lambda: plain.get_medium(7, 1.5),
        'gain': lambda: library('gain.csv', header + '1e9,3,0.1,1,0\n').get_medium(7, 1.),
        'loss tangent column': lambda: library('tangent.csv', 'frequency_hz,eps_real,loss_tangent,mu_real,mu_imag\n1e9,3,0.1,1,0\n'),
        'no header': lambda: library('bare.csv', '1e9,3,-0.1,1,0\n'),
        'negative resistance': lambda: library('active.csv', 'frequency_hz,resistance_ohm,reactance_ohm\n1e9,-5,0\n',
                                               'impedance').get_impedance(7, 1.),
    }
    for name, attempt in refused.items():
        try:
            attempt()
            refusal = None
        except ValueError as error:
            refusal = error
        p.text(f'material refusal, {name}', refusal)
        p.check(f'material is refused, {name}', refusal is not None)
    start, stop, along = 5 + 1j, 160 + 32j, np.linspace(0, 1, 9)
    laws = {'linear': start + (stop - start) * along, 'cosine': start + (stop - start) * (1 - np.cos(np.pi * along)) / 2,
            'exp': np.exp((1 - along) * np.log(start) + along * np.log(stop)), 'constant': np.full(9, start)}
    tapers = MaterialLibrary.from_entries([[str(i), kind, '5', '1', '160', '32'] for i, kind in enumerate(laws, 1)], [], '')
    for i, (kind, law) in enumerate(laws.items(), 1):
        got = np.array([tapers.get_impedance(i, 1., arc_s=s) for s in along])
        p.value(f'impedance taper, {kind}', got)
        p.check(f'impedance taper follows its law, {kind}', np.allclose(got, law, rtol=1e-12))


# --- the GHOST tab ----------------------------------------------------------
with p.step('open the GHOST tab'):
    from PySide6 import QtCore, QtWidgets

    window = p.window()
    tabs = window.main_tabs

    def page(kind):
        """A page of the suite by its class, wherever a branch keeps it."""
        names = [tabs.tabText(i) for i in range(tabs.count())]
        for index in sorted(range(tabs.count()), key=lambda i: names[i] != 'GHOST'):
            tabs.setCurrentIndex(index)
            p.pump()
            found = [w for w in tabs.widget(index).findChildren(QtWidgets.QWidget) if type(w).__name__ == kind]
            if found:
                return found[0]
        raise LookupError(f'{kind} is not in any tab')

    editor, runner = page('GeometryTab'), page('SolverTab')
    try:
        expander = page('LineExpansionTab')
    except LookupError:                 # gone, since Assembly expands lines on a vehicle
        expander = None
    ghost = page('GhostWorkspace')
    p.text('GHOST pages', ' | '.join(ghost.tabText(i) for i in range(ghost.count())))


def cells(table):
    """What a table shows, one line per row, drop-down choices included."""
    def shown(r, c):
        widget, item = table.cellWidget(r, c), table.item(r, c)
        return widget.currentText() if hasattr(widget, 'currentText') else item.text() if item else ''
    return '\n'.join(' | '.join(shown(r, c) for c in range(table.columnCount())) for r in range(table.rowCount()))


def select_rows(table, *rows):
    table.clearSelection()
    flags = QtCore.QItemSelectionModel.SelectionFlag
    for r in rows:
        table.selectionModel().select(table.model().index(r, 0), flags.Select | flags.Rows)


def choose(combo, data):
    if combo.findData(data) < 0:
        raise LookupError(f'{data} is not offered: {[combo.itemText(i) for i in range(combo.count())]}')
    combo.setCurrentIndex(combo.findData(data))


MENUS = hasattr(editor, 'normals_menu')      # UPD-165: View and Measure menus in place of rows of controls
ONE_GEOMETRY = not hasattr(runner, 'edit_geo_path')     # UPD-166: the Solver page solves what the Geometry page shows


def show_normals(wanted):
    if MENUS:
        editor.normals_menu.choose('all' if wanted else None)
        return
    choose(editor.cmb_normal_scope, 'all')
    editor.chk_show_normals.setChecked(wanted)


def isolate(material):
    editor.material_menu.choose(material) if MENUS else choose(editor.cmb_material_isolation, material)


def switch(action, checkbox, wanted):
    (getattr(editor, action) if MENUS else getattr(editor, checkbox)).setChecked(wanted)


def press(owner, action, button):
    getattr(owner, action).trigger() if hasattr(owner, action) else getattr(owner, button).click()


def solve_file(path):
    """The Solver page shall solve this file."""
    if ONE_GEOMETRY:
        editor._set_dirty(False)
        open_geometry(path)
        ghost.setCurrentWidget(runner)
    else:
        runner.edit_geo_path.setText(str(path))


def solve_editor():
    """The Solver page shall solve what the Geometry page shows."""
    if not ONE_GEOMETRY:
        runner.btn_use_tab.click()


def fill(fields):
    """Type into line edits given as (field, text) pairs."""
    for field, text in fields:
        field.setText(text)


def open_geometry(path):
    p.files.append(path)
    editor.btn_load.click()
    p.pump()


def save_geometry(path):
    path.parent.mkdir(exist_ok=True)
    p.files.append(path)
    editor.btn_save.click()
    return path.read_text(encoding='utf-8')


def validate(case):
    """Press Validate, close the report window it opens and record the findings."""
    editor.btn_validate.click()
    p.pump(lambda: editor._validation_worker is None, what='the geometry check')
    for dialog in editor.findChildren(QtWidgets.QDialog):
        dialog.reject()
    p.pump()
    findings = cells(editor.validation_results)
    status = editor.lbl_status.text()
    if case == 'sound geometry' and status.startswith(('Regions: consistent', 'No errors or warnings')):
        status = 'no complaint'      # the last of two messages wins, and either can be last
    p.text(f'findings, {case}', f'{status}\n{findings}')
    p.value(f'findings, {case}: errors, warnings, notes', [findings.count(level) for level in ('ERROR |', 'WARN |', 'INFO |')])


def drawn():
    """The outlines on the chart as rows of segment number, x, y."""
    return np.vstack([np.column_stack((np.full(len(line.get_xdata()), i), *line.get_data()))
                      for i, line in enumerate(editor.segment_lines)])


with p.step('geometry editor: open and inspect'):
    for source in EXAMPLES.iterdir():
        if source.suffix in ('.geo', '.csv'):
            shutil.copy(source, MODELS)
    open_geometry(MODELS / 'type5_two_dielectrics.geo')
    p.text('editor segments', cells(editor.table))
    p.text('editor dielectrics', cells(editor.table_diel))
    p.value('editor outlines', drawn())
    editor.cmb_geometry_units.setCurrentText('meters')
    axes = editor.canvas.ax
    p.text('editor chart labels', f'{axes.get_title()} | {axes.get_xlabel()} | {axes.get_ylabel()}')
    show_normals(True)
    arrows = editor.normal_artists[0]
    tails, heads = np.column_stack((arrows.X, arrows.Y)), np.column_stack((arrows.U, arrows.V))
    heads = heads / np.hypot(*heads.T)[:, None]     # the drawn length follows the zoom
    p.value('normal arrows', np.hstack((tails, heads)))
    outward = np.sum(heads * tails, axis=1)
    p.check('normals of clockwise bodies point outward', len(heads) == 8 and np.all(outward > .02), outward)
    switch('action_fill_materials', 'chk_fill_materials', True)
    p.text('filled materials', editor.lbl_status.text())
    areas = {region.medium[1]: region.area for region in editor._current_region_report().regions if not region.unbounded}
    p.value('area per dielectric flag', [areas[1], areas[2]])
    p.check('areas of the shell and the core', np.allclose([areas[1], areas[2]], [.1 ** 2 - .05 ** 2, .05 ** 2]), areas)
    select_rows(editor.table, 1)
    p.text('selected core interface', f'{editor.lbl_status.text()}\n{editor.normal_artists[-1].get_text()}')
    select_rows(editor.table, 0, 1)
    press(editor, 'action_min_gap', 'btn_min_gap')
    p.text('gap between shell and core', editor.lbl_gap.text())
    p.check('gap between shell and core is 25 mm', np.isclose(editor._gap_result['distance'], .025))
    isolate('d2')
    p.value('outline opacity when dielectric 2 is isolated', [line.get_alpha() for line in editor.segment_lines])
    isolate(None)
    validate('sound geometry')
    switch('action_fill_materials', 'chk_fill_materials', False)
    show_normals(False)

with p.step('geometry editor: edit and save'):
    # Turn the conductor example into the impedance example by hand.
    open_geometry(MODELS / 'type2_pec.geo')
    editor.action_ibc_add.trigger()
    editor.table_ibc.item(0, 2).setText('75')
    editor.table_ibc.item(0, 3).setText('-20')
    select_rows(editor.table, 0)
    select_rows(editor.table_ibc, 0)
    editor.action_apply_conductor_ibc.trigger()
    p.text('impedance assigned to a conductor', editor.lbl_status.text())
    editor.table.item(0, 0).setText('painted 2')
    editor.table.item(0, 2).setText('-24')
    editor.action_refine_selected.trigger()
    p.value('mesh density 24 per wavelength after refining', float(editor.table.item(0, 2).text()))
    switch('action_show_impedance', 'chk_show_impedance', True)
    lines = [artist for artist in editor.impedance_artists if hasattr(artist, 'get_color') and hasattr(artist, 'get_xdata')]
    p.value('color of a 78 ohm segment', np.unique([line.get_color() for line in lines], axis=0))
    switch('action_show_impedance', 'chk_show_impedance', False)
    titles = [ghost.tabText(ghost.indexOf(editor))]
    edited = MODELS / 'saved' / 'painted.geo'
    unsaved = editor.is_dirty()
    p.text('saved geometry', save_geometry(edited))
    titles.append(ghost.tabText(ghost.indexOf(editor)))
    p.text('page title before and after saving', ' | '.join(titles))
    p.check('edits count as unsaved until saved', unsaved and not editor.is_dirty())
    painted, example = (amplitudes(monostatic(path, 1., [12., 48.])) for path in (edited, EXAMPLES / 'type2_ibc.geo'))
    p.check('the edited conductor scatters like the impedance example', worst(painted, example) < 5e-3, worst(painted, example))
    before = drawn()
    editor.action_reverse_selected.trigger()
    p.text('reversed segment', editor.lbl_status.text())
    p.check('reversing turns the outline round', np.array_equal(drawn()[:, 1:], before[::-1, 1:]))
    validate('body drawn inside out')
    editor.action_reverse_selected.trigger()
    p.check('reversing twice restores the outline', np.array_equal(drawn(), before))

    # A material file must travel with the geometry, and every field must survive the round trip.
    def three_quarter_millimeter(dialog):
        dialog.findChild(QtWidgets.QDoubleSpinBox).setValue(.00075)
        return 1

    p.on_dialog['QDialog'] = three_quarter_millimeter
    tables = editor.table, editor.table_ibc, editor.table_diel
    open_geometry(MODELS / 'type1_csv_thin_dielectric.geo')
    editor.action_thin_layer_add.trigger()
    editor.btn_diel_add.click()
    choose(editor.table.cellWidget(0, 1), '5')
    choose(editor.table.cellWidget(0, 5), '1')
    shown = [cells(table) for table in tables]
    p.text('tables after editing', '\n--\n'.join(shown))
    p.text('saved geometry with a material file', save_geometry(MODELS / 'moved' / 'strip.geo'))
    p.check('the material file is copied beside the geometry',
            (MODELS / 'moved/radome_material.csv').read_bytes() == (EXAMPLES / 'radome_material.csv').read_bytes())
    open_geometry(MODELS / 'moved' / 'strip.geo')
    p.check('a saved geometry reads back unchanged', [cells(table) for table in tables] == shown)
    p.check('a FREDDY impedance file is accepted', ghost.attach_material_artifact('ibc', str(MODELS / 'surface_impedance.csv')))
    p.text('surface materials with a FREDDY file', cells(editor.table_ibc))
    select_rows(editor.table_ibc, 0)
    editor.btn_ibc_remove.click()
    p.text('tables after removing a surface material in use', cells(editor.table_ibc) + '\n--\n' + cells(editor.table))

with p.step('geometry editor: faulty geometry'):
    open_geometry(write_geo('faulty', [
        ('open skin 3', '3 0 0 1 0', '0 0 0 .1\n0 .1 .1 .1\n.1 .1 .1 0'),
        ('unknown layer 2', '2 0 9 0 0', outline([(.2, 0), (.3, 0), (.3, .1)])),
        ('sound 2', '2 1 0 0 0', outline([(.4, 0), (.9, 0), (.9, .5), (.4, .5)]))], (), ['1 3 0.2 1 0']))
    validate('faulty geometry')
    p.value('rows marked faulty', sorted(editor.issue_rows))
    broken = MODELS / 'broken.geo'
    broken.write_text('Title: broken\nSegment: a 2\nproperties: 2 0 0 0 0\n0 0 1\n')
    open_geometry(broken)       # the refusal is recorded with the dialogs


def run_solver():
    runner.btn_run.click()
    p.pump(lambda: not runner.job_is_running(), what='the solver')


def curves():
    """The plotted lines as {label: (angles, dBke)}."""
    return {line.get_label(): np.array(line.get_data(), float) for line in runner.canvas.ax.lines}


def solver_texts(case):
    axes = runner.canvas.ax
    p.text(f'solver page, {case}', '\n'.join([
        runner.lbl_status.text(), f'{runner.lbl_frequency_count.text()}, {runner.progress.value()}%', runner.lbl_run_dimensions.text(),
        *([] if ONE_GEOMETRY else [runner.lbl_mesh_workflow.text(), runner.lbl_linear_solver.text()]), runner.run_output_notice.text(),
        f'{axes.get_title()} | {axes.get_xlabel()} | {axes.get_ylabel()}', ' | '.join(curves())]))


ROD = (2 * INCH, 0), (1.2 * INCH, -2 * INCH)     # metal cylinder: core for cylinder(), center
with p.step('solver page: monostatic sweep in inches'):
    ghost.setCurrentWidget(runner)
    rod = write_geo('rod', [('skin 2', '2 0 0 0 0', ring(2., SIDES, (1.2, -2.)))])
    runner.cmb_units.setCurrentText('inches')
    runner.cmb_freq_mode.setCurrentIndex(0)
    runner.cmb_elev_mode.setCurrentIndex(1)
    solve_file(rod)
    fill([(runner.edit_freq_list, '0.8, 1.2'), (runner.edit_elev_start, '0'), (runner.edit_elev_stop, '100'),
          (runner.edit_elev_step, '40'), (runner.edit_output, str(MODELS / 'rod mono'))])
    rows = window.table.rowCount()
    run_solver()
    p.pump(lambda: window.table.rowCount() > rows, what='the result to reach the dataset table')
    solver_texts('monostatic')
    p.text('dataset added by the monostatic run', window.table.item(rows, 0).text())
    azimuths = np.array([0., 40., 80., 100.])       # 40 does not divide 100, so the stop is appended
    grid = RcsGrid.load(str(MODELS / 'rod mono.grim'))
    p.value('monostatic file axes', np.concatenate((grid.azimuths, grid.elevations, grid.frequencies)))
    p.text('monostatic file units', f'{list(map(str, grid.polarizations))} {grid.units}')
    p.check('monostatic file is a scattering width in dBke', (grid.linear_quantity(), grid.default_log_unit()) == ('sigma_2d', 'dBke'))
    p.value('monostatic file field', grid.rcs)
    for f in (.8, 1.2):
        truth = np.array([cylinder(f, pol, ROD[0]) for pol in POLS]) * moved(f, ROD[1], azimuths, azimuths)
        p.check(f'monostatic file is exact, {f:g} GHz', np.array_equal(grid.azimuths, azimuths) and worst(saved_amplitudes(grid, f), truth) < 1e-3)
        for pol, exact in zip(POLS, truth):
            shown = curves()[f'{f:g} GHz, {pol}']
            p.value(f'monostatic curve, {f:g} GHz {pol}', shown)
            p.check(f'monostatic curve is exact, {f:g} GHz {pol}', np.array_equal(shown[0], azimuths)
                    and np.abs(shown[1] - dbke(exact)).max() < .01, np.abs(shown[1] - dbke(exact)).max())

with p.step('solver page: bistatic sweep of the edited geometry'):
    core = (.7 * R, 60 - 20j)
    open_geometry(MODELS / 'type_4_on_impedance.geo')
    ghost.setCurrentWidget(runner)
    solve_editor()
    runner.cmb_units.setCurrentText('meters')
    choose(runner.cmb_scatter_mode, 'bistatic')
    choose(runner.cmb_mesh_workflow, 'single')
    choose(runner.bistatic_options_widget.factorization, 'compressed')
    choose(runner.bistatic_options_widget.order, 2)
    runner.cmb_elev_mode.setCurrentIndex(0)
    runner.cmb_obs_mode.setCurrentIndex(1)
    fill([(runner.edit_freq_list, '1'), (runner.edit_elev_list, '-30 22.5'), (runner.edit_obs_start, '0'), (runner.edit_obs_stop, '352.5'),
          (runner.edit_obs_step, '7.5'), (runner.edit_output, str(MODELS / 'coated.grim'))])
    rows = window.table.rowCount()
    run_solver()
    p.pump(lambda: window.table.rowCount() >= rows + 2, what='both incidence angles to reach the dataset table')
    solver_texts('bistatic')
    p.text('datasets added by the bistatic run', ' | '.join(window.table.item(r, 0).text() for r in range(rows, window.table.rowCount())))
    receivers = np.arange(0., 360., 7.5)
    for source, name in ((-30., 'coated_inc_m30.grim'), (22.5, 'coated_inc_22p5.grim')):
        grid = RcsGrid.load(str(MODELS / name))
        field = saved_amplitudes(grid, 1.)
        truth = np.array([cylinder(1., pol, core, [SHELL], receivers - source) for pol in POLS])
        p.value(f'bistatic field, incidence {source:g}', field)
        p.check(f'bistatic field is exact, incidence {source:g}', np.array_equal(grid.azimuths, receivers)
                and worst(field, truth * moved(1., CENTER, source, receivers)) < 2e-3)
        for pol, exact in zip(POLS, truth):
            shown = next(line for name, line in curves().items()
                         if name in (f'1 GHz, {pol}, incidence {source:g}deg', f'1 GHz, {pol}, incident {source:g}\N{DEGREE SIGN}'))
            p.check(f'bistatic curve is exact, incidence {source:g} {pol}', np.abs(shown[1] - dbke(exact)).max() < .02)

with p.step('solver page: boundary densities'):
    press(runner, 'action_densities', 'btn_currents')
    p.pump(lambda: not runner.job_is_running(), what='the boundary densities')
    p.text('density view', runner.lbl_result_details.text())
    p.text('density chart labels', ' | '.join(f'{a.get_title()} {a.get_xlabel()} {a.get_ylabel()}' for a in runner.canvas.fig.axes))
    for pol, channel in runner.last_density_result['channels'].items():
        p.value(f'boundary density {pol}', np.array(channel['density_real']) + 1j * np.array(channel['density_imag']))
        p.value(f'boundary density points {pol}', np.column_stack([channel[k] for k in ('centers_x', 'centers_y', 'normals_x', 'normals_y')]))

with p.step('solver page: refused input'):
    solved = runner.last_result
    for field, value in ((runner.edit_freq_list, '1, x'), (runner.edit_freq_list, '0'), (runner.edit_obs_step, '0'), (runner.edit_elev_list, '')):
        good = field.text()
        field.setText(value)
        run_solver()            # each refusal is recorded with the dialogs
        field.setText(good)
    if not ONE_GEOMETRY:
        runner.edit_geo_path.setText('nowhere.geo')
        p.text('dimensions of a missing file', runner.lbl_run_dimensions.text())
        run_solver()
    p.check('refused input starts no run', runner.last_result is solved)

with p.step('solver page: stale result'):
    choose(runner.cmb_result_view, 'rcs')
    solve_editor()
    editor.table.item(0, 2).setText('60')
    p.text('result after editing the geometry', f'{runner.btn_export.text()}\n{runner.lbl_status.text()}')
    p.check('a stale result cannot be exported', not runner.btn_export.isEnabled())


def without_stamp(text):
    """Text without the date, time and serial of a run folder."""
    return re.sub(r'run_\d{8}_\d{6}_[0-9a-f]+', 'RUN', text)


with p.step('solver page: cancel a sweep and recover its finished part'):
    folder = MODELS / 'Run_Recovery'
    earlier = set(folder.glob('*/run.json'))
    runner.cmb_units.setCurrentText('inches')
    choose(runner.cmb_scatter_mode, 'monostatic')
    choose(runner.cmb_mesh_workflow, 'check')
    choose(runner.twod_options_widget.factorization, 'dense')
    choose(runner.twod_options_widget.order, 2)
    solve_file(rod)
    fill([(runner.edit_freq_list, '0.8 0.9 1 1.1 1.2 1.3 1.4 1.5')])
    runner.chk_export_after_solve.setChecked(False)
    runner.btn_run.click()
    p.pump(lambda: not runner.lbl_frequency_count.text().startswith('0'), what='the first frequency')
    runner.btn_cancel.click()
    p.pump(lambda: not runner.job_is_running(), what='the solver to stop')
    p.text('canceled sweep', without_stamp(f'{runner.lbl_status.text()}\n{runner.progress.format()}'))
    p.check('canceling keeps the last result', runner.last_result is solved)
    left, = set(folder.glob('*/run.json')) - earlier
    p.files.append(left)
    press(runner, 'action_recover', 'btn_recover')
    p.pump()
    status = without_stamp(runner.lbl_status.text())
    p.text('recovered sweep', re.sub(r'Recovered \d|^\d(?= of)', 'Recovered #', status))      # how far it got depends on the machine
    p.value('recovered curve, 0.8 GHz VV', curves()['0.8 GHz, VV'])
    errors = {name: np.abs(shown[1] - dbke(cylinder(float(name.split()[0]), name.split()[-1], ROD[0]))).max() for name, shown in curves().items()}
    p.check('recovered curves are exact', max(errors.values()) < .01, max(errors.values()))
    runner.edit_output.setText(str(MODELS / 'recovered.grim'))
    runner.btn_export.click()
    p.pump()
    p.text('export of the recovered sweep', runner.lbl_status.text())
    finished = RcsGrid.load(str(MODELS / 'recovered.grim')).frequencies
    p.check('only finished frequencies are exported', np.array_equal(finished, np.arange(8, 16)[:len(errors) // 2] / 10), finished)


# --- runs without the interface ---------------------------------------------
SWEEP, TURNS = [.8, 1.1], [0., 45., 200.]
BODIES = {  # input folder of the run scripts: file name, segments in inches, then the arguments of cylinder()
    'FRD': ('coated', [('skin 3', '3 1 0 1 0', ring(2., SIDES, (1.2, -2.))), ('core 4', '4 1 2 1 0', ring(1.4, SIDES, (1.2, -2.)))],
            (1.4 * INCH, 60 - 20j), [(2 * INCH, *SHELL[1:])]),
    'OPN': ('metal', [('skin 2', '2 1 0 0 0', ring(1.5, SIDES, (1.2, -2.)))], (1.5 * INCH, 0), []),
}


def configured(driver, **settings):
    """Copy of a run script with some of its CONFIG lines changed, as its header asks the user to do."""
    text = (BACKEND / driver).read_text(encoding='utf-8')
    for key, value in settings.items():
        text, changed = re.subn(rf'(?m)^{key} *=.*$', lambda _: f'{key} = {value!r}', text)
        if changed != 1:
            raise LookupError(f'{driver} has {changed} settings named {key}')
    copy = p.work / driver
    copy.write_text(text, encoding='utf-8')
    return copy


def execute(*command, **environment):
    done = subprocess.run(list(map(str, command)), capture_output=True, text=True, timeout=120, cwd=p.work,
                          env=dict(os.environ, PYTHONPATH=str(p.tree / 'tools/GHOST'), **environment))
    if done.returncode:
        raise RuntimeError(done.stderr[-1500:] or done.stdout[-1500:])
    return done.stdout


def check_run(case, folder):
    """Record every .grim a run wrote and compare it with the exact series."""
    p.text(f'{case} run, files', ' '.join(sorted(path.name for path in folder.rglob('*.grim'))))
    for role, (name, _, core, layers) in BODIES.items():
        for f in SWEEP:
            path = folder / role / f'{f:.3f}GHz_{name}.grim'
            grid = RcsGrid.load(str(path))
            field = saved_amplitudes(grid, f)
            truth = [cylinder(f, pol, core, layers) * moved(f, ROD[1], TURNS, TURNS) for pol in POLS]
            p.value(f'{case} run, {path.name}', field)
            p.check(f'{case} run is exact, {path.name}', np.array_equal(grid.azimuths, TURNS) and worst(field, truth) < 2e-3, worst(field, truth))


def schedule(case, folder):
    """Record and return a run's plan: unknowns, relative cost and memory of each unit."""
    plan = json.loads((folder / 'schedule.json').read_text(encoding='utf-8'))
    for unit in plan['units']:
        p.value(f'{case} plan, {unit["unit"]}', [unit[key] for key in ('automatic_unknowns', 'cost', 'peak_gb') if key in unit])
    return plan


with p.step('local run script'):
    shared = dict(FREQUENCIES_GHZ=SWEEP, AZIMUTHS_DEG=TURNS, FRD_DIR=str(MODELS / 'FRD'), OPN_DIR=str(MODELS / 'OPN'), GEOMETRY_UNITS='inches',
                  PLANNING_WORKERS=1, MESH_STRATEGY='global')
    for role, (name, parts, _, _) in BODIES.items():
        (MODELS / role).mkdir()
        shutil.move(write_geo(name, parts, IMPEDANCES, DIELECTRICS), MODELS / role)
    output = execute(sys.executable, configured('run_local_monostatic.py', OUTPUT_DIR=str(p.work / 'local'), WORKERS=1, **shared))
    p.text('local run, summary', re.search(r'wrote=\d+.*?failed=\d+', output).group())
    folder, = (p.work / 'local').glob('run_*')
    schedule('local', folder)
    check_run('local', folder / 'results')

with p.step('batch run script'):
    execute(sys.executable, configured(
        'run_hpc_monostatic.py', OUTPUT_DIR=str(p.work / 'batch'), SUBMIT=False, N_NODES=2, N_JOBS=2, ARRAY_THROTTLE=3,
        SLURM_TIME='01:30:00', SLURM_ACCOUNT='radar', CORES_PER_NODE=8, MEM_PER_NODE='16G', SLURM_EXTRA_SBATCH=['--constraint=intel'],
        JOB_PROLOGUE=['module() { echo "module $*"; }', 'module load python'], MESH_CERTIFICATION=False, BASIS_ORDER=2,
        FACTORIZATION='dense', **shared))
    folder, = (p.work / 'batch').glob('run_*')
    wanted = {'array=0-1%3', 'nodes=1', 'cpus-per-task=8', 'mem=16G', 'time=01:30:00', 'account=radar', 'constraint=intel'}
    for job in sorted(folder.glob('*.slurm')):
        text = job.read_text(encoding='utf-8')
        p.text(f'batch run, {job.name}', without_stamp(text).replace(sys.executable, 'PYTHON'))
        p.check(f'{job.name} asks for the configured resources', wanted <= set(re.findall(r'(?m)^#SBATCH --(.*)$', text)))
    plan = schedule('batch', folder)
    p.value('batch plan, sizes and slots', [[unit[key] for key in ('nodes', 'fine_nodes', 'base_system_dofs', 'system_dofs', 'slot')]
                                            for unit in plan['units']])
    p.value('batch plan, balance', [plan['summary'][key] for key in ('makespan', 'lower_bound', 'imbalance', 'max_over_mean')])
    if os.name == 'posix':      # clusters run Linux, a Windows machine only prepares the files
        # Slurm would run this file under bash with a task number. One task may finish the whole queue.
        output = execute('bash', folder / 'submit_job1.slurm', SLURM_ARRAY_TASK_ID='1')
        p.text('batch run, summary', re.search(r'wrote=\d+.*?failed=\d+', output).group())
        check_run('batch', folder / 'results')

with p.step('exploratory run script'):
    script = configured('run_local_monostatic_exploratory.py', GEOMETRY_FILE=str(MODELS / 'FRD/coated.geo'), FREQUENCIES_GHZ=[1.1],
                        AZIMUTHS_DEG=TURNS, OUTPUT_DIR=str(p.work / 'exploratory'), MESH_MODE='primitive', PANELS_PER_PRIMITIVE=1, BASIS_ORDER=3)
    spec = importlib.util.spec_from_file_location('exploratory', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path, = module.main().glob('*.grim')
    p.text('exploratory run, file', path.name)
    field = saved_amplitudes(RcsGrid.load(str(path)), 1.1)
    truth = [cylinder(1.1, pol, *BODIES['FRD'][2:]) * moved(1.1, ROD[1], TURNS, TURNS) for pol in POLS]
    p.value('exploratory run, field', field)
    p.check('exploratory run is exact', worst(field, truth) < 2e-3, worst(field, truth))

with p.step('forecast of a larger run'):
    from ghost_backend.hpc.scheduler import predict_2d_resources_for_geometries

    path = str(MODELS / 'type4_pec_backed_coating.geo')
    with execution_scope(validate_options(dict(factorization='automatic'))):
        forecast = predict_2d_resources_for_geometries({path: [30.]}, ['TM', 'TE'], 'meters', 100000, fine_factor=1.5, n_angles=181, workers=1)[path]
    for (f, pol), row in forecast.items():
        p.value(f'forecast at {f:g} GHz, {pol} unknowns', [row[key] for key in ('nodes', 'fine_nodes', 'base_system_dofs', 'system_dofs')])
        for backend, choice in sorted(row['backend_candidates'].items()):
            p.value(f'forecast at {f:g} GHz, {pol} {backend} cost and memory', [choice['cost'], choice['peak_gb']])
        dense = row['backend_candidates']['dense']['peak_gb']
        p.check(f'the {pol} forecast has room for the dense matrix', dense > 16 * row['system_dofs'] ** 2 / 2 ** 30, dense)


# --- Line Expansion ---------------------------------------------------------
SPAR, SPAR_AT = .05, (.02, .03)                         # meters: radius of the round section, where it is drawn
LEVEL = (-.3, .4, .1), (.3, .4, .1), (0, 0, 1)          # start, end and normal of a wire
SLANTED = (.1, -.2, 0.), (.45, .1, .2), (0, .2, 1)


def wire(f_ghz, start, end, normal, azimuths, elevations, oblique=False):
    """Closed form for a straight metal wire: sqrt(sigma) shaped ((VV, HH, VH), azimuth, elevation).

    Its section is drawn at SPAR_AT in the plane whose +y is `normal`. The exact
    cylinder is turned from the wire's polarization frame into the radar's.
    `oblique` takes it at the frequency seen across the wire.
    """
    k = 2 * np.pi * f_ghz * 1e9 / C0
    start, end, normal = (np.asarray(v, float) for v in (start, end, normal))
    length = np.linalg.norm(end - start)
    t = (end - start) / length
    up = normal - (normal @ t) * t
    up /= np.linalg.norm(up)
    a, e = np.meshgrid(np.radians(azimuths), np.radians(elevations), indexing='ij')
    look = np.stack((-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)), -1)     # +y is the nose, +x the right side
    h = np.stack((-np.cos(a), -np.sin(a), 0 * a), -1)
    v = np.cross(h, look)
    along = look @ t
    across = np.sqrt(1 - along ** 2)
    c, s = (h @ t) / across, (v @ t) / across
    reach = look @ (SPAR_AT[0] * np.cross(t, up) + SPAR_AT[1] * up) / (1 if oblique else across)
    shape = length * np.sinc(k * length * along / np.pi) * np.exp(1j * k * (look @ (start + end) + 2 * reach)) / np.sqrt(4 * np.pi)
    seen = across if oblique else np.ones_like(across)
    te, tm = (np.vectorize(lambda q: cylinder(f_ghz * q, pol, (SPAR, 0))[0])(seen) * shape for pol in POLS)
    return np.stack((te * c ** 2 - tm * s ** 2, te * s ** 2 - tm * c ** 2, -(tm + te) * c * s))


def expand(case):
    """Press Expand && save; return sqrt(sigma) shaped (channel, azimuth, elevation) and the file it wrote."""
    output = MODELS / f'{case}.grim'
    expander.output_edit.setText(str(output))
    expander.run_button.click()
    p.pump(lambda: not expander.job_is_running(), what='the line expansion')
    p.text(f'line expansion, {case}', re.sub(r'\S+e-\d+ deg', '0 deg', expander.status_label.text()))      # rounding of a zero twist
    grid = RcsGrid.load(str(output))
    p.value(f'line expansion, {case}', grid.rcs[:, :, 0])
    return np.moveaxis(grid.rcs[:, :, 0], -1, 0), grid


def set_row(table, row, first, values):
    for column, value in enumerate(values, first):
        table.item(row, column).setText(str(value))


if expander is not None:
    with p.step('line expansion: straight and chained sections'):
        ghost.setCurrentWidget(expander)
        spar = write_geo('spar', [('skin 2', '2 0 0 0 0', ring(SPAR, SIDES, SPAR_AT))])
        track, (first, last) = MODELS / 'path.csv', np.array(SLANTED[:2])
        track.write_text(''.join('%.12g, %.12g, %.12g, 0, 0.2, 1\n' % tuple(point) for point in (first, .7 * first + .3 * last, last)))
        p.files.append([spar])
        expander.add_button.click()
        set_row(expander.section_table, 0, 1, np.ravel(LEVEL))
        p.files.extend([spar, track])
        expander.import_path_button.click()
        p.text('line expansion, table of sections', expander.status_label.text() + '\n' + cells(expander.section_table))
        choose(expander.coordinate_units, 'meters')
        choose(expander.geometry_units, 'meters')
        expander.angle_step.setValue(1.)
        grid_fields = [expander.grid_fields[key] for key in ('frequencies_ghz', 'azimuths_deg', 'elevations_deg')]
        fill(zip(grid_fields, ('2', '0:340:20', '-35, 0, 20')))
        azimuths, elevations = np.arange(0., 360., 20.), np.array([-35., 0., 20.])
        two, grid = expand('sections')
        p.text('line expansion, file', f'{list(map(str, grid.polarizations))} {grid.units}')
        truth = wire(2., *LEVEL, azimuths, elevations) + wire(2., *SLANTED, azimuths, elevations)
        p.check('expanded wires follow the closed form', np.array_equal(grid.azimuths, azimuths) and np.array_equal(grid.elevations, elevations)
                and worst(two, truth) < 2e-3, worst(two, truth))

    with p.step('line expansion: base and mirror image'):
        base = RcsGrid(azimuths, elevations, np.array([2.]), ['VV', 'HH'], rcs=point_targets(azimuths, elevations, [2.]), units=grid.units)
        base.save(str(MODELS / 'base.grim'))
        fill([(field, '') for field in grid_fields] + [(expander.body_edit, str(MODELS / 'base.grim'))])
        expander.mirror.setChecked(True)
        total, _ = expand('mirrored on a base')
        images = wire(2., *LEVEL, -azimuths, elevations) + wire(2., *SLANTED, -azimuths, elevations)     # x -> -x leaves VV and HH alone
        added = total - np.moveaxis(base.rcs[:, :, 0], -1, 0)
        p.check('base, wires and mirror images add up', worst(added, (truth + images)[:2]) < 2e-3, worst(added, (truth + images)[:2]))
        expander.body_edit.clear()
        expander.mirror.setChecked(False)

    with p.step('line expansion: oblique correction and corner'):
        select_rows(expander.section_table, 1, 2)
        expander.remove_button.click()
        expander.oblique.setChecked(True)
        expander.oblique_solves.setValue(4)
        fill(zip(grid_fields, ('2', '0, 10, 20', '0, 45')))
        alone, _ = expand('oblique')
        truth = wire(2., *LEVEL, [0., 10., 20.], [0., 45.], oblique=True)
        p.check('obliquely lit wire follows the closed form', worst(alone[:2], truth[:2]) < 1e-2, worst(alone[:2], truth[:2]))
        expander.add_corner_button.click()
        width, length = .3, .8      # a floor and a wall that open to the nose and upward
        set_row(expander.corner_table, 0, 0, (-length / 2, 0, 0, length / 2, 0, 0, 0, 0, 1, 0, 1, 0, width))
        cornered, _ = expand('oblique with a corner')
        corner = (cornered - alone)[:2, 0, 1]       # seen along its bisector
        dihedral = 8 * np.pi * (width * length / (C0 / 2e9)) ** 2
        p.check('the corner on its bisector is a dihedral', np.allclose(np.abs(corner) ** 2, dihedral, rtol=1e-6), np.abs(corner) ** 2 / dihedral)

    with p.step('line expansion: cancel and refusals'):
        kept = MODELS / 'oblique with a corner.grim'
        before = kept.read_bytes()
        expander.run_button.click()
        expander.cancel_button.click()
        p.pump(lambda: not expander.job_is_running(), what='the expansion to stop')
        p.text('line expansion, canceled', expander.status_label.text())
        for case, field, value in (('backward sweep', grid_fields[1], '20:0:5'), ('steep axis', expander.attitude_fields['axis_el_deg'], '95'),
                                   ('no output', expander.output_edit, '')):
            good = field.text()
            field.setText(value)
            expander.run_button.click()
            p.pump(lambda: not expander.job_is_running(), what='the refusal')
            p.text(f'line expansion refusal, {case}', expander.status_label.text())
            field.setText(good)
        p.check('canceling and refusals keep the earlier file', kept.read_bytes() == before)

p.finish()
