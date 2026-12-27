"""UPD-128: the Legend button and the views of Phase Analysis and Polarization, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python legend_button.py PICTURES [PART ...]

views   every view: off stays off whatever happens, and on again gives the same legends as at first
after   ordinary plots drawn after an analysis: the same legends as in a window that never had an analysis
others  slides, a name with an underscore, and a view that is left while the button is off
linked  the I/Q views with linked panels: on again the same legends as at first
"""
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
helpers = HERE.parent / 'UPD-126' / 'legend_cases.py'
wanted, sys.argv[2:] = sys.argv[2:] or ['views', 'after', 'others', 'linked'], []
exec(compile(helpers.read_text(encoding='utf-8').split("\nfor part in sys.argv")[0].replace('Path(__file__)', f'Path({str(helpers)!r})'), str(helpers), 'exec'))

PAGES = ('phase_analysis', 'phase_view'), ('polarization', 'pol_view')
ORDINARY = 'azimuth_rect', 'azimuth_polar', 'frequency', 'elevation_sweep', 'compare', 'cdf'       # Sector Statistics asks for settings first
bad = 0


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


def legends():
    window.plot_canvas.draw()
    return [entries(ax) for ax in window.plot_figure.axes]


def calm(longest=10.):
    """Until no analysis and no plot is being prepared in the background."""
    end = time.monotonic() + longest
    while time.monotonic() < end and (window.inline_analysis._analysis_runner.busy or window._background_job_active() or getattr(window, '_ordinary_plot_pending', False)):
        app.processEvents()
        time.sleep(.003)
    settle(window, .12)


def again():
    next(b for b in window.inline_analysis.findChildren(QPushButton) if b.text() == 'Update').click()
    calm()


def page(name):
    button(window, name).click()
    calm()


def view(combo, index):
    getattr(window.inline_analysis, combo).setCurrentIndex(index)
    settle(window, .05)
    again()


def every_view():
    for name, combo in PAGES:
        views = getattr(window.inline_analysis, combo)
        for index in range(views.count()):
            yield name, combo, index, views.itemText(index)


def new_window(names=('rocket', 'plate')):
    fresh(files(names, azimuths=np.arange(0., 20.), polarizations=('HH', 'HV', 'VH', 'VV')))
    calm()


def views():
    new_window()
    for name, combo, index, title in list(every_view()):
        window.chk_plot_legend.setChecked(True)
        page(name)
        view(combo, index)
        shown = legends()
        window.plot_figure.savefig(pictures / f'{name} {title.replace("/", "-")}.png', facecolor=window.plot_figure.get_facecolor())
        axis = window.inline_analysis.axis_combo
        first = axis.currentIndex()
        window.chk_plot_legend.setChecked(False)
        settle(window, .05)

        def other_axis():
            for n in range(axis.count()):
                axis.setCurrentIndex(n)
                again()
                if any(legends()):
                    return
            axis.setCurrentIndex(first)
            again()

        def behind():
            window.inline_analysis._analysis_async_threshold = 0
            again()
            del window.inline_analysis._analysis_async_threshold

        def hold():
            window.btn_hold.setChecked(True)
            again()
            back = legends()
            window.btn_hold.setChecked(False)
            assert not any(back), 'with Hold'
        ways = {'at once': lambda: None, 'Update': again, 'another axis': other_axis, 'an analysis in the background': behind, 'Hold': hold,
                'Grid': lambda: (window.chk_plot_grid_visible.toggle(), settle(window, .05), window.chk_plot_grid_visible.toggle()),
                'another theme': lambda: (window._apply_application_palette('Colorful', persist=False), settle(window, .1), window._apply_application_palette('Dark', persist=False)),
                'another view and back': lambda: (view(combo, (index + 1) % getattr(window.inline_analysis, combo).count()), view(combo, index)),
                'the other page and back': lambda: (page(PAGES[name == 'phase_analysis'][0]), again(), page(name), view(combo, index)),
                'another size': lambda: (window.resize(1300, 800), settle(window, .2), window.resize(1500, 900), settle(window, .2))}
        came = []
        for way, do in ways.items():
            try:
                do()
                settle(window, .05)
                if any(legends()):
                    came.append(way)
                    window.chk_plot_legend.setChecked(True), window.chk_plot_legend.setChecked(False)
            except AssertionError as error:
                came.append(str(error))
            except Exception as error:
                came.append(f'{way}: {error!r}'[:120])
        say(not came, f'{title}: off stays off' + (f'; the legend CAME BACK after: {", ".join(came)}' if came else ''))
        window.chk_plot_legend.setChecked(True)
        settle(window, .1)
        now = legends()
        say(now == shown, f'{title}: on again {[len(n) for n in now]} entries, at first {[len(n) for n in shown]}' + ('' if now == shown else f'; {now} instead of {shown}'))
        again()
        say(legends() == shown, f'{title}: and the same after Update')


def ordinary(part):
    window.main_tabs.setCurrentIndex(0)
    choose_rows(window, 0, 1)
    window.list_az.selectAll(), pick(window.list_pol, [0]), pick(window.list_elev, [0])
    pick(window.list_freq, [0]) if part != 'frequency' else (window.list_freq.selectAll(), pick(window.list_az, [0]))
    settle(window, .05)
    window._plot_controls_by_tab['plotting'][part].click()
    calm()
    settle(window, .3)
    return legends()


def after():
    controls = None
    new_window()
    controls = [part for part in ORDINARY if part in window._plot_controls_by_tab['plotting']]
    alone = {part: ordinary(part) for part in controls}
    print('    buttons:', ', '.join(f'{part} {[len(n) for n in alone[part]]}' for part in controls), '| not there:', [part for part in ORDINARY if part not in controls])
    new_window()
    for name, combo, index, title in list(every_view()):
        wrong = []
        for part in controls:
            choose_rows(window, 0, 1)
            pick(window.list_az, [0]), window.list_freq.selectAll()
            page(name)
            view(combo, index)
            if ordinary(part) != alone[part]:
                wrong.append(f'{part}: {legends()} instead of {alone[part]}')
        say(not wrong, f'{title}, then {len(controls)} ordinary plots: every legend is there' if not wrong else f'{title}: {"; ".join(wrong)[:600]}')


def others():
    from GRIM_Backend.reports.figure_capture import PlotFigureSource
    new_window(('_first', 'second'))
    for name, combo, index, title in list(every_view()):
        choose_rows(window, 0, 1)
        window.chk_plot_legend.setChecked(True)
        page(name)
        view(combo, index)
        said = legends()
        for on in (True, False):
            window.chk_plot_legend.setChecked(on)
            settle(window, .1)
            _label, spec = PlotFigureSource(window).capture('plotting')
            (pictures / f'slide {name} {title.replace("/", "-")} {"on" if on else "off"}.png').write_bytes(spec.image_png)
            if any(legends()) != (on and any(said)):
                say(False, f'{title}: after a picture for a slide the legend is {"gone" if on else "back"}')
        print(f'    a name that begins with an underscore, {title}: {said}'[:330])
        page('polarization' if name == 'phase_analysis' else 'phase_analysis')
        again()
        window.chk_plot_legend.setChecked(True)
        settle(window, .1)
        there = legends()
        again()
        say(legends() == there, f'left {title} with the button off, on again in the other page: {[len(n) for n in there]} entries, after Update {[len(n) for n in legends()]}')


def linked():
    new_window()
    for name, combo, index, title in list(every_view()):
        if not title.startswith('I/Q'):
            continue
        page(name)
        window.inline_analysis.iq_controls.linked_checkbox.setChecked(True)
        view(combo, index)
        shown = legends()
        window.chk_plot_legend.setChecked(False)
        again()
        say(not any(legends()), f'{title}, linked: off stays off')
        window.chk_plot_legend.setChecked(True)
        settle(window, .1)
        now = legends()
        say(now == shown, f'{title}, linked: on again {[len(n) for n in now]} entries, at first {[len(n) for n in shown]}')


for part in wanted:
    print(f'== {part}', flush=True)
    try:
        globals()[part]()
    except Exception:
        say(False, f'{part} ended: {traceback.format_exc()[-1200:]}')
print(f'{bad} WRONG', flush=True)
leave(0)
