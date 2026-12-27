"""One job across the tabs, checked at every hand-off.

FREDDY exports the impedance of a coating. GHOST reads that file and solves a coated rod. Plotting shows the
rod's cut and image. Assembly puts the rod and a point on a vehicle. The vehicle is imaged, combined with an
older file, and reported in the PPT tab. Truth is computed here: the transmission-line impedance, the exact
series of a round cylinder, and the closed forms of a point and of a straight line.
"""
from probe_kit import Probe, point_targets
import io
import struct

import numpy as np
from scipy.special import hankel2, jv

p = Probe('handoff', paths=('tools/GHOST', 'tools/FREDDY'))

from matplotlib.image import imread
from GRIM_Backend.datasets.grid import RcsGrid
from ghost_backend.assembly import fields
try:
    from GRIM_Backend.assembly.calculation import workflow
except ImportError:                     # a version from before UPD-122
    from ghost_backend.assembly import workflow
from ghost_backend.execution.options import execution_scope, validate_options
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ibc.batch import export_pec_ibc_thickness_batch, plan_ibc_thickness_batch
from ibc.compute import ConstantMaterial, LoadedLayer

C0, ETA0, INCH = 299792458., 376.730313668, .0254
TONES = np.linspace(8., 11., 13)                    # GHz
EPS, MU, THICK = 3 - .3j, 1.4 - .2j, .05 * INCH     # the coating
RADIUS, AXIS = .02, (.06, -.04)                     # the rod in its own 2-D drawing, off center, meters
MIDDLE, TILT = 40., np.array([30.])                  # the looks at the vehicle, deg
SECTOR = MIDDLE + np.arange(-15., 16., 1.5)
POLS = ['VV', 'HH', 'VH']
SIGMA_3D = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
# CAD axes: +x right, +y nose, +z up. A point at the left rear and the rod across the deck near the nose.
SPOT, ROD = (-.15, -.25, .1), ((-.1, .3, .1), (.05, .3, .1))
SIZE = .05 * np.exp(.4j)


# --- truth ------------------------------------------------------------------
def wavenumber(ghz):
    return 2 * np.pi * np.asarray(ghz, float) * 1e9 / C0


def coating(ghz):
    """Impedance of the metal-backed coating seen from outside, by the transmission-line formula."""
    index = np.sqrt(EPS * MU)
    return 1j * ETA0 * np.sqrt(MU / EPS) * np.tan(wavenumber(ghz) * index * THICK)


def rod(ghz, ohms):
    """Exact 2-D amplitudes B (TM, TE) of a centered round rod with a surface impedance, sigma = |B|^2 / 4k."""
    n, x = np.arange(40), wavenumber(ghz) * RADIUS
    slope = lambda f: (f(n - 1, x) - f(n + 1, x)) / 2
    answer = []
    for load in (1j * ETA0 / ohms, 1j * ohms / ETA0):       # d(ln u)/d(kr) of E along the rod, then of H
        a = -(slope(jv) - load * jv(n, x)) / (slope(hankel2) - load * hankel2(n, x))
        answer.append(-4j * np.sum(np.where(n == 0, 1, 2) * (-1.) ** n * a))
    return np.array(answer)


def shifted(ghz, around):
    """Phase of the rod for standing at AXIS in its drawing, seen at an angle around the line."""
    return np.exp(2j * wavenumber(ghz) * (AXIS[0] * np.cos(around) + AXIS[1] * np.sin(around)))


def looks(az, el, nose=0.):
    """Directions to the radar and its V and H in CAD axes, for a nose seen at this azimuth."""
    a, e = np.meshgrid(np.radians(np.asarray(az, float) - nose), np.radians(el), indexing='ij')
    forward, left = np.array([0., 1, 0]), np.array([-1., 0, 0])
    d = np.cos(e)[..., None] * (np.cos(a)[..., None] * forward + np.sin(a)[..., None] * left)
    d = d + np.sin(e)[..., None] * np.array([0, 0, 1.])
    h = -np.sin(a)[..., None] * forward + np.cos(a)[..., None] * left
    return d, np.cross(h, d), h                             # V points down, as Assembly documents


def channels(e, v, h):
    along_v, along_h = np.sum(e * v, -1), np.sum(e * h, -1)
    return np.stack([along_v ** 2, along_h ** 2, along_v * along_h], -1)


def vehicle(az, nose=0., tones=TONES):
    """Exact F of the point and of the rod on the vehicle, shaped (az, el, f, pol). sigma = 4 pi |F|^2."""
    d, v, h = looks(az, TILT, nose)
    start, end = map(np.array, ROD)
    length, t = np.linalg.norm(end - start), (end - start) / np.linalg.norm(end - start)
    unit = lambda w: w / np.linalg.norm(w, axis=-1)[..., None]
    along, across = channels(unit(t - (d @ t)[..., None] * d), v, h), channels(unit(np.cross(t, d)), v, h)
    # The drawing stands across the line: its x axis along t x up, its y axis up.
    around = np.arctan2(d[..., 2], d @ np.cross(t, [0, 0, 1.]))
    total = []
    for f in tones:
        k, (tm, te) = wavenumber(f), rod(f, coating(f))
        path = length * np.sinc(k * length * (d @ t) / np.pi) * np.exp(1j * k * (d @ (start + end))) * shifted(f, around)
        total.append(SIZE * np.exp(2j * k * (d @ np.array(SPOT)))[..., None] * np.array([1, 1, 0])
                     + (te * across - tm * along) * path[..., None] / (4 * np.pi))
    return np.stack(total, 2)


CIRCLE = np.arange(0., 181., 1.5)                   # looks of the rod's file, deg
EXACT = np.array([rod(f, coating(f)) for f in TONES])       # shaped (f, TM TE)


def near(name, found, truth, share):
    """Check numbers against the truth. share is the allowed error relative to the largest value."""
    found, truth = np.asarray(found), np.asarray(truth)
    if found.shape != truth.shape:
        p.check(name, False, f'shape {found.shape} instead of {truth.shape}')
        return
    worst, peak = np.abs(found - truth).max(), np.abs(truth).max()
    p.check(name, worst <= share * peak, f'off by {worst / peak:.1e} of the peak, {share:.0e} allowed')


def db(power):
    return 10 * np.log10(power)


# --- FREDDY to GHOST ----------------------------------------------------------
with p.step('FREDDY exports the coating'):
    (plan,) = plan_ibc_thickness_batch(p.work, 'coat', '0.05', '0.05', '0.01', 'in')
    layer = LoadedLayer(.1, False, 0., ConstantMaterial(EPS, MU), None)     # the batch sets the thickness
    export_pec_ibc_thickness_batch([plan], [layer], 0, list(TONES))

with p.step('GHOST solves a rod with that coating'):
    sides = 72
    turn = -(np.arange(sides + 1) + .5) * 2 * np.pi / sides                 # clockwise, normals outward
    corner = RADIUS * np.sqrt(2 * np.pi / sides / np.sin(2 * np.pi / sides))    # the circle's area
    ring = np.column_stack([np.cos(turn), np.sin(turn)]) * corner
    rows = '\n'.join('%.12g %.12g %.12g %.12g' % (*a, *b) for a, b in zip(ring[:-1] + AXIS, ring[1:] + AXIS))
    (p.work / 'rod.geo').write_text(f'Title: rod\nSegment: skin\nproperties: 2 0 40 0 0\n{rows}\n'
                                    f'IBCS_Resistances:\n40 {plan.path.name}\nDielectrics:\n', encoding='utf-8')
    snapshot, folder = load_geometry_snapshot(p.work / 'rod.geo', {})
    with execution_scope(validate_options(dict(factorization='dense', basis_order=1))):
        result = solver.solve_monostatic_rcs_2d(snapshot, list(TONES), list(CIRCLE), 'meters', folder)
    export_result_to_grim(result, str(p.work / 'rod.grim'))
    solved = RcsGrid.load(str(p.work / 'rod.grim'))
    p.value('rod: solved field', solved.rcs[::6, 0])
    p.text('rod: polarizations and units', f'{list(map(str, solved.polarizations))} {solved.units}')
    near('rod: the coated rod equals its exact series', solved.rcs[:, 0], (EXACT[:, ::-1] * shifted(
        TONES, np.radians(CIRCLE)[:, None])[..., None]) / (2 * np.sqrt(wavenumber(TONES)))[:, None], 5e-3)

with p.step('impedance between the exported rows'):
    from ghost_backend.twod.geometry import _load_impedance_csv
    table, between = _load_impedance_csv(str(plan.path)), (TONES[1:] + TONES[:-1]) / 2
    reflection = lambda z: (np.asarray(z) - ETA0) / (np.asarray(z) + ETA0)
    p.value('worst reflection error between the exported rows', round(float(np.abs(
        reflection([table.sample(f) for f in between]) - reflection(coating(between))).max()), 5))
    near('GHOST reads the exported impedance at every row', [table.sample(f) for f in TONES], coating(TONES), 1e-9)

# --- GHOST to Assembly ----------------------------------------------------------
BODY = .002 * point_targets(SECTOR, TILT, TONES, POLS)
NOSES = [0.] + [90., -135.] * ('nose_azimuth_deg' in workflow.FeatureAssemblyRequest.__dataclass_fields__)


def assemble(name, az, body=BODY, extra=(), **options):
    """Write a body file, put the point and the rod on it, and return the plan and the total F."""
    RcsGrid(az, TILT, TONES, POLS, rcs=np.sqrt(4 * np.pi) * body, units=SIGMA_3D, extra=dict(extra)).save(
        str(p.work / f'{name}_body.grim'))
    plan = workflow.prepare_feature_assembly(workflow.FeatureAssemblyRequest(
        base_grim=f'{name}_body.grim', output_grim=f'{name}.grim', coordinate_units='meters',
        surface_mesh='deck.stl', surface_units='meters', point_locations_csv='points.csv',
        point_datasets={'ball': 'ball.grim'}, line_locations_csv='lines.csv', line_datasets={'rod': 'rod.grim'},
        base_dir=str(p.work), **options))
    workflow.execute_feature_assembly(plan)
    return plan, RcsGrid.load(str(plan.output_path)).rcs / np.sqrt(4 * np.pi)


with p.step('Assembly puts the rod and a point on a vehicle'):
    x, y, z = (.3, .5, .1)
    box = np.array([[i, j, k] for i in (-x, x) for j in (-y, y) for k in (-z, z)])
    faces = box[[[1, 7, 3], [1, 5, 7], [0, 2, 6], [0, 6, 4], [0, 1, 3], [0, 3, 2], [4, 7, 5], [4, 6, 7],
                 [0, 5, 1], [0, 4, 5], [2, 3, 7], [2, 7, 6]]]
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    flip = np.sum(normals * faces.mean(1), 1) < 0
    faces[flip], normals[flip] = faces[flip][:, ::-1], -normals[flip]
    with open(p.work / 'deck.stl', 'wb') as out:
        out.write(bytes(80) + struct.pack('<I', len(faces)))
        for normal, corners in zip(normals, faces):
            out.write(np.concatenate([normal, corners.ravel()]).astype('<f4').tobytes() + bytes(2))
    around, up = np.arange(0., 361., 30.), np.arange(-90., 91., 15.)
    ball = np.sqrt(4 * np.pi) * SIZE * np.ones((len(around), len(up), len(TONES), 3)) * [1, 1, 0]
    RcsGrid(around, up, TONES, POLS, rcs=ball, units=SIGMA_3D, extra={
        **fields.point_pattern_convention_metadata(), 'time_convention': 'exp(+jwt)'}).save(str(p.work / 'ball.grim'))
    (p.work / 'points.csv').write_text('placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z\n'
                                       'spot,ball,%r,%r,%r,0,0,1,0,1,0\n' % SPOT)
    (p.work / 'lines.csv').write_text('line_id,dataset_id,segment_index,x1,y1,z1,x2,y2,z2,n1x,n1y,n1z,n2x,n2y,n2z\n'
                                      'seam,rod,1,%r,%r,%r,%r,%r,%r,0,0,1,0,0,1\n' % (*ROD[0], *ROD[1]))
    built = {}
    for nose in NOSES:
        assembly, total = assemble(f'vehicle{nose:g}', SECTOR + nose, **(dict(nose_azimuth_deg=nose) if nose else {}))
        built[nose] = total
        case = f'vehicle with the nose at {nose:g} deg'
        p.value(f'{case}: field', total[::4])
        p.text(f'{case}: advice', '\n'.join(assembly.validation_warnings))
        near(f'{case}: body, point and coated rod add up exactly', total, BODY + vehicle(SECTOR + nose, nose), 5e-3)
    for nose in NOSES[1:]:
        near(f'turning the azimuth origin by {nose:g} deg changes nothing else', built[nose], built[0.], 1e-9)

with p.step('a body in the polarization axes of the Datasets tab'):
    # Datasets converts turntable files to V pointing up. In Assembly V points down, which flips VH and HV.
    plan, total = assemble('conic', SECTOR, BODY * [1, 1, -1], {'polarization_basis': 'grim_conic_spherical_vh_v1'})
    p.value('conic body: field', total[::4])
    p.value('conic body: error in VV, HH and VH', np.abs(total - built[0.]).max((0, 1, 2)).round(9))
    p.text('conic body: advice', '\n'.join(plan.validation_warnings))
    if hasattr(fields, 'in_assembly_polarization_basis'):       # main adds the two kinds of VH as they are
        near('a body with V pointing up gives the same vehicle', total, built[0.], 1e-9)

# --- the files in the window -------------------------------------------------------
older = .01 * point_targets(SECTOR + 3, TILT, TONES, POLS)
RcsGrid(SECTOR, TILT, TONES, POLS, rcs=older, units=SIGMA_3D).save(str(p.work / 'older.grim'))
AT = np.abs(TONES - 10).argmin()
NAMES = ['rod', 'older', 'conic_body', *(f'vehicle{nose:g}' for nose in NOSES)]


def select(*names):
    table = window.table
    rows = {table.item(row, 0).text(): row for row in range(table.rowCount())}
    table.clearSelection()
    flags = QItemSelectionModel.SelectionFlag
    for name in names:
        table.selectionModel().setCurrentIndex(table.model().index(rows[name], 0), flags.Select | flags.Rows)
    p.pump()


def choose(**wanted):
    """Select values in the parameter lists pol, freq, elev and az. None selects everything."""
    for name, values in wanted.items():
        shown = getattr(window, f'list_{name}')
        have = shown.coordinate_values()
        same = (lambda v: str(v) in values) if name == 'pol' else (
            lambda v: np.isclose(float(v), values, atol=1e-6).any())
        shown.select_rows([row for row, v in enumerate(have) if values is None or same(v)], clear=True)
    p.pump()


def press(page, role):
    """Open a plot page, click a plot button and wait until its picture is on screen."""
    window._activate_plot_tab(page)
    window._plot_controls_by_tab[page][role].click()
    p.pump(lambda: not getattr(window, '_ordinary_plot_pending', False) 
           and not getattr(window, '_isar_busy', False), what='the plot')
    return window._plot_contexts[page].plot_figure


with p.step('load the files into the window'):
    from PySide6.QtCore import QItemSelectionModel, Qt
    window = p.window()
    window._handle_files_dropped([str(p.work / f'{name}.grim') for name in NAMES])
    p.pump(lambda: window.table.rowCount() == len(NAMES), what='the files to load')
    p.text('files in the window', '\n'.join(' | '.join(window.table.item(row, column).text() for column in range(2))
                                            for row in range(window.table.rowCount())))

with p.step('Plotting shows the coated rod'):
    select('rod')
    choose(pol=['HH'], freq=[10.], elev=[0.], az=None)
    axes = press('plotting', 'azimuth_rect').axes[0]
    drawn = np.asarray(axes.lines[0].get_ydata(), float)
    p.value('rod cut: levels', drawn)
    p.text('rod cut: labels', f'{axes.get_xlabel()} | {axes.get_ylabel()}')
    sigma = np.abs(EXACT[:, 0]) ** 2 / (4 * wavenumber(TONES))
    # The file keeps a width in meters. dBke is that width times k.
    level = sigma[AT] * (wavenumber(10.) if 'ke' in axes.get_ylabel().lower() else 1)
    p.check('rod cut: the level is the exact width', np.abs(drawn - db(level)).max() < .06,
            f'largest error {np.abs(drawn - db(level)).max():.3f} dB')

# --- images ----------------------------------------------------------------------------
UNIT_M = {'in': INCH, 'ft': .3048, 'm': 1., 'cm': .01, 'mm': .001}


def pixels(figure):
    """Pixel centers in meters, levels and axis labels of the image on screen."""
    axes = next(ax for ax in figure.axes if ax.images or any(isinstance(a, QuadMesh) for a in ax.collections))
    scale = UNIT_M[axes.get_xlabel().rsplit('(', 1)[1].rstrip(')')]
    if axes.images:
        left, right, low, high = axes.images[0].get_extent()
        cells = np.ma.filled(np.ma.asarray(axes.images[0].get_array(), float), -np.inf)
        edges = np.linspace(left, right, cells.shape[1] + 1), np.linspace(low, high, cells.shape[0] + 1)
    else:
        mesh = next(a for a in axes.collections if isinstance(a, QuadMesh))
        corners = mesh.get_coordinates()
        cells = np.ma.filled(np.ma.asarray(mesh.get_array(), float), -np.inf).reshape(corners.shape[0] - 1, -1)
        edges = corners[0, :, 0], corners[:, 0, 1]
    return [(e[1:] + e[:-1]) / 2 * scale for e in edges] + [cells, f'{axes.get_xlabel()} | {axes.get_ylabel()}']


def image(name, parts, center, native=True, az=None):
    """Form the image of a dataset around one azimuth and find its parts.

    Parts are given as (X, Y), with X toward azimuth 0 and Y toward azimuth 90. The image shows the distance
    toward higher azimuths across and the distance away from the radar upward. Main mirrors the first one for
    files that do not come from the 2-D solver.
    """
    select(name)
    choose(pol=['VV'], freq=None, elev=None, az=az)
    x, y, level, axes = pixels(press('isar', 'isar_image'))
    p.text(f'image of {name}: axes', axes)
    c, s = np.cos(np.radians(center)), np.sin(np.radians(center))
    for label, (X, Y) in enumerate(parts, 1):
        place = np.array([(Y * c - X * s) * (1 if native else -1), -(X * c + Y * s)])
        close = np.hypot(x[None] - place[0], y[:, None] - place[1]) <= .07
        row, column = np.unravel_index(np.where(close, level, -np.inf).argmax(), level.shape)
        found = np.array([x[column], y[row]])
        p.value(f'image of {name}: place of part {label}, m', found.round(4))
        p.check(f'image of {name}: part {label} is where it was put', np.hypot(*(found - place)) < .025,
                f'found at {found.round(3)}, put at {place.round(3)}')


with p.step('images show every part where it was put'):
    from matplotlib.collections import QuadMesh
    from GRIM_Backend.isar import source_frame
    # A rod shows its front, one radius closer to the radar, which stands at azimuth 90 here.
    image('rod', [(AXIS[0], AXIS[1] + RADIUS)], 90., az=CIRCLE[abs(CIRCLE - 90) <= 15])
    for nose in NOSES:
        # Seen from above, the nose points toward the azimuth given for it and the left side 90 deg further.
        ahead, middle = np.radians(nose), np.radians(MIDDLE + nose)
        nose_way, left_way, radar_way = (np.array([np.cos(a), np.sin(a)]) for a in (ahead, ahead + np.pi / 2, middle))
        # Tilted looks pull a part at height z toward the radar by z tan(tilt).
        place = SPOT[1] * nose_way - SPOT[0] * left_way + SPOT[2] * np.tan(np.radians(TILT[0])) * radar_way
        image(f'vehicle{nose:g}', [place], MIDDLE + nose, hasattr(source_frame, 'VEHICLE_FRAME'))

# --- an assembled vehicle together with an older file ----------------------------------------
with p.step('the vehicle combined with an older file'):
    whole = np.sqrt(4 * np.pi) * built[0.]
    for button, truth in (('coherent_add', whole + older), ('coherent_sub', whole - older)):
        before = window.table.rowCount()
        select('vehicle0', 'older')
        getattr(window, f'btn_{button}').click()
        p.pump(lambda: not window._background_job_active() and window._background_worker is None, what=button)
        p.text(f'{button} with an older file: status', window.status.currentMessage())
        grid = window.table.item(before, 0).data(Qt.ItemDataRole.UserRole)
        near(f'{button} with an older file is exact', grid.rcs, truth, 1e-6)
    before = len(p.dialogs)
    select('vehicle0', 'conic_body')
    window.btn_coherent_add.click()
    p.pump(lambda: not window._background_job_active() and window._background_worker is None, what='the sum')
    grid = window.table.item(window.table.rowCount() - 1, 0).data(Qt.ItemDataRole.UserRole)
    p.text('adding a file whose V points the other way', '\n'.join(
        [window.status.currentMessage(), *p.dialogs[before:], str(grid.history)]))

# --- the report ---------------------------------------------------------------------------------
with p.step('PPT reports the vehicle'):
    ppt = window.ppt_workspace
    tabs = window.main_tabs
    tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index('PPT'))
    p.pump()
    ppt.no_datasets_button.click()
    for n in range(ppt.dataset_list.count()):
        if ppt.dataset_list.item(n).text() in ('vehicle0', 'older'):
            ppt.dataset_list.item(n).setCheckState(Qt.CheckState.Checked)
    p.pump()
    ppt.set_plot_kind('azimuth_rect')
    for combo, value in ((ppt.polarization_combo, 'VV'), (ppt.elevation_combo, TILT[0])):
        combo.setCurrentIndex([combo.itemData(n) for n in range(combo.count())].index(value))
    ppt.select_frequencies([10.])
    p.pump()
    ppt.build_preview_button.click()
    p.pump()
    p.text('report: status', ppt.status_label.text())
    (panel,) = [spot.plot for slide in ppt.preview_plan.slides for spot in slide.plots]
    found = {line.label: np.asarray(line.y, float) for line in panel.series}
    p.text('report: panel', f'{panel.title} | {panel.x_label} | {panel.y_label} | {" / ".join(found)}')
    for name, field in (('vehicle0', whole), ('older', older)):
        near(f'report: levels of {name}', found[name], db(np.abs(field[:, 0, AT, 0]) ** 2), 1e-6)

with p.step('PPT copies the figures of the Plotting tab'):
    source = getattr(ppt, '_figure_source', None)               # main has no such button
    if source is not None:
        for page, role in (('isar', 'isar_image'), ('plotting', 'azimuth_rect')):
            select('vehicle0')
            choose(pol=['VV'], freq=None if page == 'isar' else [10.], elev=[TILT[0]], az=None)
            figure = press(page, role)
            axes = figure.axes[0]
            look = lambda: [figure.get_size_inches().tolist(), axes.get_xlim(), axes.get_ylim(),
                            axes.get_position().bounds, axes.xaxis.label.get_color()]
            before = look()
            label, plot = source.capture(page)
            p.check(f'{role}: copying leaves the picture on screen as it was', look() == before, (before, look()))
            picture = imread(io.BytesIO(plot.image_png))[..., :3]
            p.text(f'{role}: name and title on the slide', f'{label} | {plot.title}')
            p.value(f'{role}: size and dark share of the slide picture', [*picture.shape, np.mean(picture.min(-1) < .9).round(2)])
            p.check(f'{role}: the picture goes into the deck', ppt.add_figure_to_deck(page), ppt.status_label.text())
        p.text('figures offered', ' / '.join(label for _, label in source.choices()))
        # A plot that is still being prepared already carries its new name.
        window._plot_async_threshold = 1
        choose(freq=None, az=[MIDDLE])
        window._plot_controls_by_tab['plotting']['frequency'].click()
        waiting, shown = window._ordinary_plot_pending, figure.axes[0].get_xlabel()
        try:
            answer = source.capture('plotting')[0]
        except ValueError as refusal:
            answer = f'refused: {refusal}'
        p.check('PPT never copies the old picture under a new name', not (waiting and answer == 'Frequency'
                and shown.startswith('Azimuth')), f'the picture shows {shown}, PPT calls it {answer}')
        p.pump(lambda: not window._ordinary_plot_pending, what='the plot')
        p.text('figure after the plot is ready', source.capture('plotting')[0])

p.finish()
