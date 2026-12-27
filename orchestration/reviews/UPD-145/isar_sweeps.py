"""UPD-145: every picture of an exported sweep of ISAR images shows its own step, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python isar_sweeps.py PICTURES

ISAR images, composite images and Azimuth vs. Downrange, swept over elevation and polarization's other axes that they allow, for one and
two datasets, with ordinary names and with names that contain "updated". Each saved picture is compared, dot for dot, with the image that
is made by hand for the same samples. Then a dataset without the last two elevations: the export says the same whatever its name is.
"""
import io
import json
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
helpers = HERE.parent / 'UPD-024_to_028' / 'window.py'
exec(compile(helpers.read_text(encoding='utf-8'), str(helpers), 'exec'))
from PIL import Image
from PySide6.QtWidgets import QMessageBox
from GRIM_Backend.ui.sweep_export import SweepExporter

pictures = Path(sys.argv[1])
pictures.mkdir(parents=True, exist_ok=True)
errors, bad = [], 0
sys.excepthook = lambda *all_of_it: errors.append(''.join(traceback.format_exception(*all_of_it))[-900:])
for kind_ in 'question', 'warning', 'information', 'critical':
    setattr(QMessageBox, kind_, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))
AZIMUTHS, FREQUENCIES, ELEVATIONS = np.arange(-12., 12.5, 1.), np.linspace(8., 12., 41), np.array([0., 5., 10., 15.])
CHANNELS = ['VV', 'HH']


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


def target_file(seed, elevations=ELEVATIONS):
    """Point targets whose strengths change from one elevation to the next."""
    rng = np.random.default_rng(seed)
    places, strengths = rng.uniform(-.5, .5, (4, 2)), rng.normal(size=(4, len(ELEVATIONS), 2)) + 1j * rng.normal(size=(4, len(ELEVATIONS), 2))
    a, f = np.radians(AZIMUTHS)[:, None], FREQUENCIES[None] * 1e9
    field = np.zeros((len(AZIMUTHS), len(elevations), len(FREQUENCIES), 2), complex)
    for (x, y), strength in zip(places, strengths):
        wave = np.exp(4j * np.pi * f / 299792458. * (x * np.cos(a) + y * np.sin(a)))
        for e in range(len(elevations)):
            field[:, e] += wave[..., None] * strength[e]
    return RcsGrid(AZIMUTHS, elevations, FREQUENCIES, CHANNELS, rcs=field, units=UNITS)


def quiet(longest=30.):
    end, still = time.monotonic() + longest, 0
    while time.monotonic() < end and still < 3:
        app.processEvents()
        timer = getattr(window, '_autoplot_timer', None)
        busy = (timer is not None and timer.isActive() or getattr(window, '_ordinary_plot_pending', False) or getattr(window, '_isar_busy', False)
                or window._background_job_active() or window.plot_slider._debounce.isActive())
        still = 0 if busy else still + 1
        time.sleep(.004)
    settle(window, .05)
    return still >= 3


def datasets(names, elevations=(ELEVATIONS, ELEVATIONS)):
    window.table.setRowCount(0)
    settle(window, .05)
    for n, name in enumerate(names):
        add(window, target_file(n + 1, elevations[n]), name)
    window.btn_auto_plot.setChecked(False)
    choose_rows(window, *range(len(names)))
    settle(window, .1)


def choose(elevation):
    for listing, rows in (window.list_az, range(len(AZIMUTHS))), (window.list_freq, range(len(FREQUENCIES))), (window.list_elev, [elevation]), (window.list_pol, [0]):
        pick(listing, rows)
    settle(window, .05)


def picture():
    data = io.BytesIO()
    window.plot_figure.savefig(data, format='png', dpi=window.plot_figure.dpi)
    data.seek(0)
    with Image.open(data) as source:
        return np.asarray(source.convert('RGB')).copy()


def slide_over(axis):
    button_ = window._plot_controls_by_tab['isar']['slider']
    if not button_.isChecked():
        button_.click()
    settle(window, .05)
    bar = window.plot_slider
    bar.combo_axis.setCurrentIndex(bar.combo_axis.findData(axis))
    settle(window, .1)


def export():
    folder = Path(tempfile.mkdtemp(dir=work)) / 'sweep'
    exporter = SweepExporter(window, folder, kind='images', seconds=.1)
    exporter.start()
    end = time.monotonic() + 60.
    while not exporter.finished and time.monotonic() < end:
        app.processEvents()
        time.sleep(.002)
    ended = exporter.finished
    if not ended:
        exporter.cancel()
    quiet()
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    shown = []
    for frame in manifest['frames']:
        with Image.open(folder / frame['file']) as image:
            shown.append(np.asarray(image.convert('RGB'))[:-32].copy())
    return manifest['status'] if ended else 'never ended', manifest['detail'], shown


def draw(kind):
    window._plot_controls_by_tab['isar'][kind].click()
    quiet()


window = open_window(1500, 900)
window._show_plot_workspace('isar')
settle(window, .3)
for kind in 'isar_image', 'isar_composite', 'az_vs_range':
    for names in ('one',), ('one', 'two'), ('one updated', 'updated two'):
        datasets(names)
        slide_over('elevation')
        truth = []
        for row in range(len(ELEVATIONS)):
            choose(row)
            draw(kind)
            truth.append(picture())
        if window.last_plot_mode != kind:
            say(False, f'{kind}: the plot is {window.last_plot_mode}, {window.status.currentMessage()[:200]!r}')
            break
        choose(0)
        draw(kind)
        window.grab().save(str(pictures / f'{kind}, {len(names)}.png'))
        status, detail, shown = export()
        faults = [] if status == 'complete' and len(shown) == len(truth) else [f'{status} {detail!r}, {len(shown)} pictures of {len(truth)}']
        for n, (found, want) in enumerate(zip(shown, truth)):
            if found.shape != want.shape or np.any(found != want):
                same = [m + 1 for m, each in enumerate(truth) if each.shape == found.shape and not np.any(each != found)]
                faults.append(f'picture {n + 1} differs from the image made by hand' + (f'; it is that of step {same[0]}' if same else ''))
        if len({each.tobytes() for each in shown}) < len(shown):
            faults.append('two pictures are the same')
        say(not faults and not errors, f'{kind}, {" and ".join(names)}: {len(shown)} pictures' + ''.join(f'; {each}' for each in faults + errors[:1]))
        errors.clear()
    seen = {}
    for names in ('one', 'two'), ('one', 'updated'), ('updated', 'two'):
        datasets(names, (ELEVATIONS, ELEVATIONS[:2]))
        slide_over('elevation')
        choose(0)
        draw(kind)
        status, detail, shown = export()
        for real, short in zip(names, ('A', 'B')):
            detail = detail.replace(real if real != 'updated' or detail.count('updated') < 2 else 'updated', short, 1) if real in detail and real != 'updated' else detail
        seen[names] = status, detail, len(shown)
    say(len({(status, count) for status, _, count in seen.values()}) == 1 and not errors, f'{kind}, the second without the last two elevations: {seen}' + ''.join(errors[:1]))
    errors.clear()
print(bad, 'WRONG', flush=True)
from probe_kit import leave
leave(0)
