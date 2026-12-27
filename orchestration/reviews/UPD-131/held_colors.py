"""UPD-131 to 133: legends and colors of held curves in Magnitude + phase and Frequency phase-slope fit, and the panels linked to an I/Q view, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python held_colors.py PICTURES [PART ...]

which    every view with one to three datasets, button on, off and on again: which panels have a legend
colors   both views with one to twelve held datasets and looks: names, colors above and below, a curve drawn again, removed, with a color of its own
linked   the panels beside an I/Q view: with one unit, with two units, with the button off and on, with Hold
dots     every view with one to three datasets as pictures, to compare two versions dot for dot (see compare_dots.py)
markers  markers on held curves, then the next dataset; and three on each new curve with two to nine looks
crowded  two to ten looks with long names in three windows: does a legend cover something?
"""
import json
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
pattern = HERE.parent / 'UPD-130' / 'panel_legends.py'
parts, sys.argv[2:] = sys.argv[2:] or ['which', 'colors', 'linked', 'dots', 'markers', 'crowded'], ['curves']
exec(compile(pattern.read_text(encoding='utf-8').split("\nfor part in wanted:")[0].replace('HERE = Path(__file__).resolve().parent', f'HERE = Path({str(pattern.parent)!r})'), str(pattern), 'exec'))
from PySide6.QtCore import Qt
from matplotlib.colors import to_hex
MAGNITUDE, SLOPE = VIEWS[:2]
# The panel that has one curve for each look, and the curves of the other panel: the solid one, which has its color, and the dashed one.
PANELS = {MAGNITUDE[1]: (0, 'Wrapped', 'Locally unwrapped'), SLOPE[1]: (1, 'Local unwrapped phase', 'Fit')}
ALL = (*VIEWS, ('phase_analysis', 'Phase residual A − B'))


def legends():
    window.plot_canvas.draw()
    return [None if ax.get_legend() is None or not ax.get_legend().get_visible() else [text.get_text().replace('\n', ' ') for text in ax.get_legend().get_texts()]
            for ax in window.plot_figure.axes]


def press(on):
    window.chk_plot_legend.setChecked(on)
    settle(window, .1)


def which():
    begin(['rocket', 'plate', 'sphere'])
    seen = {}
    for page, title in ALL:
        for count in 1, 2, 3:
            show_view(page, title) if count == 1 else held(count - 1)
            first = legends()
            press(False)
            off = legends()
            press(True)
            again = legends()
            renew()
            after = legends()
            seen[f'{title}, {count}'] = [each and len(each) for each in first]
            want = {**dict.fromkeys(('Channel strengths / ratios', 'HV / VH reciprocity', 'Channel phase difference'), [True, True]), SLOPE[1]: [True, count > 1],
                    MAGNITUDE[1]: [count > 1, True]}.get(title, [False])
            has = [each is not None for each in first]
            say((has == want or title.startswith('Phase residual')) and not any(off) and again == first and after == first,
                f'{title}, {count}: legends {seen[f"{title}, {count}"]}' + ('' if has == want else f', expected {want}') + ('' if not any(off) else '; OFF shows some') + (
                    '' if again == first else f'; on again {again}') + ('' if after == first else f'; after Update {after}') + (f' {first[PANELS[title][0]]}' if title in PANELS and count > 1 else ''))
    (pictures / 'which.json').write_text(json.dumps(seen, indent=1), encoding='utf-8')


def curves_of(ax):
    return [line for line in ax.lines if not str(line.get_label()).startswith('_')]


def pairs():
    """The panel with one curve for each look, and the solid and the dashed curves of the other one."""
    number, solid, dashed = PANELS[window.inline_analysis.phase_view.currentText()]
    one, two = window.plot_figure.axes[number], window.plot_figure.axes[1 - number]
    return curves_of(one), *([line for line in curves_of(two) if line.get_label().endswith(f' · {end}')] for end in (solid, dashed))


def truth_of(look):
    """What the curve of a look and its solid curve in the other panel hold, from the field in the file."""
    values = field(look[0])[look[1], 0, :, CHANNELS.index(window.inline_analysis.fixed['polarization'].currentText())]
    phase = np.degrees(np.unwrap(np.angle(values)))
    if window.inline_analysis.phase_view.currentText() == MAGNITUDE[1]:
        return 20 * np.log10(np.abs(values)), phase
    return phase - np.polyval(np.polyfit(f - f.mean(), phase, 1), f - f.mean()), phase


def rules(looks, names, picked=()):
    """Every curve belongs to the look that its entry names, has the color of its phase, and no other curve of the panel has it."""
    wrong = []
    single, solid, dashed = pairs()
    number = PANELS[window.inline_analysis.phase_view.currentText()][0]
    if not len(single) == len(solid) == len(dashed) == len(looks):
        return [f'{len(single)}, {len(solid)} and {len(dashed)} curves for {len(looks)} looks']
    entries = legends()[number]
    colors = [line.get_color() for line in single]
    if len(looks) > 1:
        if entries is None:
            return ['the panel with one curve for each look has no legend']
        legend = window.plot_figure.axes[number].get_legend()
        for proxy, said in zip(legend.legend_handles, entries):
            told = said.replace(' … ', ' | ').split(' | ')     # A short entry has only the beginning of the name.
            named = [(dataset, azimuth) for dataset, azimuth in looks
                     if (len({d for d, _ in looks}) == 1 or names[dataset] == told[0] or '…' in said and names[dataset].startswith(told[0]))
                     and (len({a for _, a in looks}) == 1 or f'azimuth={azimuth} deg' == told[-1])]
            if len(named) != 1:
                wrong.append(f'{said!r} names {len(named)} looks')
                continue
            want, phase = truth_of(named[0])
            line = next((line for line in single if line.get_color() == proxy.get_color()), None)
            if line is None or np.abs(line.get_ydata() - want).max() > 1e-2:
                wrong.append(f'{said!r}: the curve of this color is another one')
                continue
            same = [each for each in solid if np.abs((each.get_ydata() - phase + 180.) % 360. - 180.).max() < 1e-2]
            if len(same) != 1 or same[0].get_color() != line.get_color():
                wrong.append(f'{said!r}: its phase has {[each.get_color() for each in same]}, not {line.get_color()}')
    elif entries is not None:
        wrong.append(f'a single look has a legend in both panels: {entries}')
    if len(looks) <= 10 and len(set(colors)) != len(colors):
        wrong.append(f'the same color twice: {colors}')
    wrong += [f'the dashed curve {each.get_label()!r} has the color of its solid one' for each, line in zip(dashed, solid)
              if each.get_color() == line.get_color() and each._grim_dataset_key not in picked][:2]
    return wrong + faults()


def colors():
    for view in MAGNITUDE, SLOPE:
        print(f'  {view[1]}', flush=True)
        colors_in(view)


def colors_in(view):
    names, number = ['rocket', 'plate', 'sphere'], PANELS[view[1]][0]
    begin(names)
    show_view(*view)
    looks = [(0, 0)]
    found = rules(looks, names)
    say(not found, f'one dataset: {[to_hex(line.get_color()) for ax in window.plot_figure.axes for line in curves_of(ax)]}' + ''.join(f'; {each}' for each in found[:4]))
    for look in (1, 0), (2, 0):
        held(*look)
        looks.append(look)
        found = rules(looks, names)
        say(not found, f'{len(looks)} datasets: {legends()[number]} {[to_hex(line.get_color()) for line in pairs()[0]]}' + ''.join(f'; {each}' for each in found[:4]))
    save(f'three datasets {view[1]}')
    # Each one again, in another order.
    was = {line._grim_dataset_key: line.get_color() for line in pairs()[0]}
    for look in (1, 0), (0, 0), (2, 0), (0, 0):
        held(*look)
        now = {line._grim_dataset_key: line.get_color() for line in pairs()[0]}
        found = rules(looks, names)
        say(now == was and not found, f'{names[look[0]]} drawn again: the colors {"stay" if now == was else f"were {was}, now {now}"}' + ''.join(f'; {each}' for each in found[:4]))
    # A color of the user's, then every dataset again, then taken back.
    keys = [line._grim_dataset_key for line in pairs()[0]]
    window._set_dataset_plot_style([keys[1]], color='#ff00ff')
    settle(window, .1)
    found = rules(looks, names, keys)
    say(not found and '#ff00ff' in [line.get_color() for line in pairs()[0]], 'a color picked for one dataset' + ''.join(f'; {each}' for each in found[:4]))
    for look in looks:
        held(*look)
    found = rules(looks, names, keys)
    say(not found and '#ff00ff' in [line.get_color() for line in pairs()[0]], 'and all drawn again' + ''.join(f'; {each}' for each in found[:4]))
    window._set_dataset_plot_style([keys[1]])
    settle(window, .1)
    found = rules(looks, names)
    say(not found, f'and taken back: {[to_hex(line.get_color()) for line in pairs()[0]]}' + ''.join(f'; {each}' for each in found[:4]))
    # One is removed, and another look takes its place.
    window._remove_plot_dataset(keys[1])
    settle(window, .1)
    left = [look for look in looks if any(np.abs(line.get_ydata() - truth_of(look)[0]).max() < 1e-2 for line in pairs()[0])]
    found = rules(left, names)
    say(not found and len(left) == 2, f'one removed, {len(left)} left: {legends()[number]}' + ''.join(f'; {each}' for each in found[:4]))
    held(1, 3)
    left.append((1, 3))
    found = rules(left, names)
    say(not found, f'another look instead: {legends()[number]} {[to_hex(line.get_color()) for line in pairs()[0]]}' + ''.join(f'; {each}' for each in found[:4]))
    for theme in 'Windows Classic', 'Colorful', 'Neutral Dark', 'Dark':
        window._apply_application_palette(theme, persist=False)
        settle(window, .15)
        found = rules(left, names)
        held(1, 3)
        found += rules(left, names)
        say(not found, f'{theme}' + ''.join(f'; {each}' for each in found[:4]))
    looks = [(d, a) for a in range(4) for d in range(3)]
    show_view(*view)
    for count, look in enumerate(looks[1:], 2):
        held(*look)
        found = rules(looks[:count], names) if count <= 10 else [each for each in faults() if 'legend' in each or 'cut' in each]
        say(not found, f'{count} looks, plot {share():.0%} wide' + ''.join(f'; {each}' for each in found[:4]))
        if count in (6, 10, 12):
            save(f'{count} looks {view[1]}')


def linked():
    begin(['rocket', 'plate', 'sphere'])
    analysis = window.inline_analysis
    button(window, 'phase_analysis').click()
    calm()
    titles = [analysis.phase_view.itemText(n) for n in range(analysis.phase_view.count())]
    for title in [each for each in titles if each.startswith('I/Q')]:
        for units in 'one unit', 'two units':
            choose_rows(window, 0, 1)
            window.table.item(1, 0).data(Qt.UserRole).units['rcs_log_unit'] = 'dB' if units == 'two units' else UNITS['rcs_log_unit']
            hold(False)
            analysis.iq_controls.linked_checkbox.setChecked(True)
            analysis.phase_view.setCurrentIndex(analysis.phase_view.findText(title))
            settle(window, .05)
            pick(window.list_az, [0]), pick(window.list_elev, [0]), pick(window.list_pol, [0]), window.list_freq.selectAll()
            renew()
            for way in 'once', 'Hold':
                if way == 'Hold':
                    hold(True)
                    pick(window.list_az, [2])
                    renew()
                first = legends()
                seen = []
                for on in False, True, False, True:
                    press(on)
                    seen.append(legends())
                small = analysis._iq_controller.axes[1:]
                said = str(small[0].get_ylabel()) if small else ''
                want_small = [('units in legend' in said), False] if small else []
                has = [ax.get_legend() is not None and ax.get_legend().get_visible() for ax in small]
                alone = title == 'I/Q trajectory' and way == 'once'      # A single trajectory has a legend on request.
                right = not any(map(any, (seen[0], seen[2]))) and seen[1] == seen[3] and (seen[1] == first or alone and not first[0] and len(seen[1][0]) == 1) and has == want_small
                say(right, f'{title}, {units}, {way}: legends {[each and len(each) for each in first]}, on again {[each and len(each) for each in seen[1]]}, {len(small)} linked' + (
                    '' if right else f', axis {said!r}') + (f' {first[1]}' if len(first) > 1 and first[1] else ''))
            hold(False)
    window.table.item(1, 0).data(Qt.UserRole).units['rcs_log_unit'] = UNITS['rcs_log_unit']


def dots():
    begin(['rocket', 'plate', 'sphere'])
    found = {}
    for page, title in ALL:
        for count in 1, 2, 3:
            show_view(page, title) if count == 1 else held(count - 1)
            window.plot_canvas.draw()
            found[f'{title}, {count}'] = np.asarray(window.plot_canvas.buffer_rgba())[..., :3].copy()
    analysis = window.inline_analysis
    for link in False, True:
        for title in [analysis.phase_view.itemText(n) for n in range(analysis.phase_view.count())]:
            if title.startswith('I/Q'):
                analysis.iq_controls.linked_checkbox.setChecked(link)
                show_view('phase_analysis', title)
                window.plot_canvas.draw()
                found[f'{title}{", linked" * link}'] = np.asarray(window.plot_canvas.buffer_rgba())[..., :3].copy()
    np.savez_compressed(pictures / 'dots.npz', **found)
    say(len(found) > 20, f'{len(found)} pictures')


def markers():
    names = ['rocket', 'plate', 'sphere']
    begin(names)

    def click(line, at):
        x, y = line.get_transform().transform(line.get_xydata()[at])
        for what in 'button_press_event', 'button_release_event':
            window.plot_canvas.callbacks.process(what, MouseEvent(what, window.plot_canvas, x, y, button=1))
        settle(window, .1)
    for view in MAGNITUDE, SLOPE:
        window._clear_plot_markers(redraw=False)
        show_view(*view)
        window.btn_markers.setChecked(True)
        click(pairs()[0][0], 5)
        count = len(window._plot_marker_list())
        held(1)
        found = rules([(0, 0), (1, 0)], names)
        say(count == 1 and len(window._plot_marker_list()) == 1 and not found, f'{view[1]}: {count} marker placed, {len(window._plot_marker_list())} after the next dataset' + ''.join(f'; {each}' for each in found[:4]))
        for at in 12, 30, 50, 80:
            click(pairs()[0][-1], at)
        many = len(window._plot_marker_list())
        held(2)
        found = rules([(0, 0), (1, 0), (2, 0)], names)
        say(many == 5 and len(window._plot_marker_list()) == 5 and not found, f'{view[1]}: {many} markers, {len(window._plot_marker_list())} after the third' + ''.join(f'; {each}' for each in found[:4]))
        # So many that a panel has more markers than curves.
        window._clear_plot_markers(redraw=False)
        show_view(*view)
        looks = [(d, a) for a in range(4) for d in range(3)][:9]
        for count, look in enumerate(looks, 1):
            if count > 1:
                held(*look)
            found = rules(looks[:count], names)
            say(not found, f'{view[1]}: {count} looks, {len(window._plot_marker_list())} markers, {len({line.get_color() for line in pairs()[0]})} colors' + ''.join(f'; {each}' for each in found[:4]))
            for at in 5, 15, 25:
                click(pairs()[0][-1], at)
        window.btn_markers.setChecked(False)


def crowded():
    begin(['sounding rocket with four large fins, run 1', 'sounding rocket with four large fins, run 2', 'sounding rocket with four large fins, run 3'])
    for size in (1100, 700), (1280, 720), (1500, 900):
        window.resize(*size)
        settle(window, .3)
        for view in MAGNITUDE, SLOPE:
            show_view(*view)
            for number, look in enumerate([(d, a) for a in range(4) for d in range(3)][1:10], 2):
                held(*look)
                found = faults()
                say(not found, f'{size[0]} x {size[1]}, {view[1]}, {number} looks: plot {share():.0%} wide' + ''.join(f'; {each}' for each in found[:4]))
                if found:
                    save(f'crowded {view[1]} {size[0]} {number}')


for part in parts:
    print(f'== {part}', flush=True)
    try:
        globals()[part]()
    except Exception:
        say(False, f'{part} ended: {traceback.format_exc()[-1500:]}')
print(bad, 'WRONG', flush=True)
leave(0)
