"""How long do the I/Q views take to draw, and how much of it is the search for a place for the legend?

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python drawing_time.py PICTURES [VIEW:DATASETS:AZIMUTHS:FREQUENCIES ...]

A legend without a place asks Matplotlib for the best one, for which every sample is compared with up to ten boxes, for every size of the
legend that is tried. The legend is put beside the plot afterward, so that place is never used.
"""
import sys
from pathlib import Path

HERE_ = Path(__file__).resolve().parent
cases_, sys.argv[2:] = sys.argv[2:] or ['I/Q trajectory:1:3601:21', 'I/Q trajectory:4:3601:41', 'I/Q overlay A / B:2:18001:1', 'I/Q repeated runs:8:3601:1'], ['tools']
__file__ = str(HERE_.parent / 'UPD-138' / 'cleared_plot.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in asked:')[0], __file__, 'exec'), globals())
from matplotlib.legend import Legend
from GRIM_Backend.ui import iq_analysis

spent = dict(best=0., fit=0., draw=0.)
counted = dict(best=0, fit=0, draw=0)


def timed(owner, name, key):
    function = getattr(owner, name)

    def wrapper(*more, **options):
        began = time.perf_counter()
        try:
            return function(*more, **options)
        finally:
            spent[key] += time.perf_counter() - began
            counted[key] += 1
    setattr(owner, name, wrapper)


timed(Legend, '_find_best_position', 'best')
view_class = next(each for each in vars(iq_analysis).values() if isinstance(each, type) and hasattr(each, '_fit_legend'))
timed(view_class, '_fit_legend', 'fit')
timed(type(figure), 'draw', 'draw')


def done():
    end = time.monotonic() + 300.
    while time.monotonic() < end:
        app.processEvents()
        if not analysis._analysis_runner.busy and 'Preparing' not in analysis.summary.text():
            break
        time.sleep(.01)
    settle(window, .2)


for case_ in cases_:
    view_, datasets_, azimuths_, frequencies_ = (lambda a, *b: (a, *map(int, b)))(*case_.rsplit(':', 3))
    begin()
    window.table.setRowCount(0)
    settle(window, .05)
    names_ = [f'run {n + 1}' for n in range(datasets_)]
    files[:] = [File(n, name, np.linspace(0., 360., azimuths_), [0.], np.linspace(8., 12., frequencies_), ('VV',)) for n, name in enumerate(names_)]
    for row, file in enumerate(files):
        add(window, file.grid, file.name)
        file.grid = window.table.item(row, 0).data(Qt.UserRole)
    select(*names_)
    for key in spent:
        spent[key], counted[key] = 0., 0
    began_ = time.perf_counter()
    parameters(frequency='all' if view_ == 'I/Q trajectory' else 0, azimuth='all', elevation=0, polarization='VV')
    page('phase', view_)
    choose(analysis.axis_combo, 'Azimuth')
    done()
    axes_ = max(figure.axes, key=lambda a: len(a.lines))
    print(f'{view_}, {datasets_} datasets, {azimuths_:,} azimuths, {frequencies_} frequencies: {len(axes_.lines)} lines with {sum(len(x.get_xdata()) for x in axes_.lines):,} points; '
          f'{time.perf_counter() - began_:.1f} s until it stands. {counted["draw"]} drawings {spent["draw"]:.1f} s, legend fitted {counted["fit"]} times {spent["fit"]:.1f} s, '
          f'best place looked for {counted["best"]} times {spent["best"]:.1f} s. {analysis.summary.text()[:120]}', flush=True)
    for key in spent:
        spent[key], counted[key] = 0., 0
    window.resize(window.width(), window.height() - 40)
    settle(window, .3)
    window.plot_canvas.draw()
    print(f'      another height of the window: {counted["draw"]} drawings {spent["draw"]:.1f} s, best place looked for {counted["best"]} times {spent["best"]:.1f} s', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(0)
