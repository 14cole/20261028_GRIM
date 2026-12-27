"""Export of a sweep with many samples: does each picture show its own step? Found by the Plotting session, older than UPD-138.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python long_sweep.py PICTURES

An analysis with more than 25,000 samples of all its cuts together is calculated in the background. For each view the slider goes to
every step by hand first, and what is drawn is kept once the calculation is done. Then the sweep is exported, and what is on screen
when each picture is taken is compared with these steps.
"""
import hashlib
import sys
from pathlib import Path

HERE_ = Path(__file__).resolve().parent
sys.argv[2:] = ['tools']
__file__ = str(HERE_.parent / 'UPD-138' / 'cleared_plot.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in asked:')[0], __file__, 'exec'), globals())
STEPS = [8., 9., 10., 11.]


def drawn_now():
    """A sum of all curves and points on the figure."""
    total = hashlib.sha256()
    for axes in figure.axes:
        for line in axes.lines:
            total.update(np.round(np.asarray(line.get_xydata(), float), 9).tobytes())
        for points in axes.collections:
            if hasattr(points, 'get_offsets'):
                total.update(np.round(np.ma.filled(np.ma.asarray(points.get_offsets(), float), np.nan), 9).tobytes())
    return total.hexdigest()[:12]


def done():
    end = time.monotonic() + 60.
    while time.monotonic() < end:
        app.processEvents()
        if not analysis._analysis_runner.busy and 'Preparing' not in analysis.summary.text():
            break
        time.sleep(.01)
    settle(window, .2)


def case(view, number, azimuths):
    begin()
    window.table.setRowCount(0)
    settle(window, .05)
    names = [f'run {n + 1}' for n in range(number)]
    files[:] = [File(n, name, np.linspace(0., 360., azimuths), [0.], STEPS, ('VV',)) for n, name in enumerate(names)]
    for row, file in enumerate(files):
        add(window, file.grid, file.name)
        file.grid = window.table.item(row, 0).data(Qt.UserRole)
    select(*names)
    parameters(frequency=0, azimuth='all', elevation=0, polarization='VV')
    page('phase', view)
    choose(analysis.axis_combo, 'Azimuth')
    done()
    slider = button_('slider')
    if not slider.isChecked():
        slider.click()
    settle(window, .1)
    bar = window.plot_slider
    combo = bar.findChildren(type(analysis.axis_combo))[0]
    combo.setCurrentIndex(combo.findData('frequency'))
    done()
    own = []
    for step in range(len(STEPS)):
        bar.slider.setValue(step)
        settle(window, .3)
        done()
        own.append(drawn_now())
    assert len(set(own)) == len(own), 'two steps look the same'
    folder, seen, capture = Path(tempfile.mkdtemp(dir=work)) / 'sweep', [], SweepExporter._capture

    def record(self, ok, detail):
        found = drawn_now()
        seen.append((self.index, own.index(found) if found in own else None))
        capture(self, ok, detail)
    SweepExporter._capture = record
    exporter = SweepExporter(window, folder, kind='images', seconds=.1)
    exporter.start()
    end = time.monotonic() + 60.
    while not exporter.finished and time.monotonic() < end:
        app.processEvents()
        time.sleep(.004)
    SweepExporter._capture = capture
    done()
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    wrong = {f'{STEPS[index]:g} GHz': 'another plot' if found is None else f'{STEPS[found]:g} GHz' for index, found in seen if index != found}
    say(not wrong and len(manifest['frames']) == len(STEPS), f'{view}, {number} datasets with {azimuths:,} azimuths ({number * azimuths:,} samples): the export says {manifest["status"]!r}, '
        f'{len(manifest["frames"])} pictures' + (f'; these show another step: {wrong}' if wrong else ', each with its own step'))
    slider.click()
    settle(window, .1)


for entries in (('Phase residual A − B', 2, 3601), ('Phase residual A − B', 2, 18001), ('I/Q overlay A / B', 2, 18001), ('Magnitude + phase', 1, 36001), ('I/Q repeated runs', 8, 3601)):
    try:
        case(*entries)
    except Exception:
        say(False, f'{entries}: {traceback.format_exc()[-900:]}')
print(bad, 'WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(0)
