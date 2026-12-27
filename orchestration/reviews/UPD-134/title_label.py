"""UPD-134: does the title of a phase or polarization view run into the y label, in low windows with held curves?

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python title_label.py PICTURES [short] [medium] [long]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
pattern = HERE / 'residual_names.py'
wanted_names, sys.argv[2:] = sys.argv[2:] or ['short', 'medium', 'long'], ['curves']
exec(compile(pattern.read_text(encoding='utf-8').split("\nfor part in parts:")[0], str(pattern), 'exec'))
SETS = {'short': ['rocket', 'plate', 'sphere', 'empty 1', 'empty 2'],
        'medium': ['rocket run 1', 'rocket run 2', 'rocket run 3', 'empty range day 1', 'empty range day 2'],
        'long': [f'sounding rocket with four large fins, run {n}' for n in (1, 2, 3)] + ['empty range with the absorber in place, day 1', 'empty range with the absorber in place, day 2']}
ALL = (*VIEWS, ('phase_analysis', RESIDUAL), *(('phase_analysis', title) for title in ('I/Q trajectory', 'I/Q overlay A / B', 'I/Q difference A − B', 'I/Q phase / delay compensation', 'I/Q repeated runs')))


def touching():
    """Titles and y labels whose letters share the same place, with the pixels as they are drawn."""
    window.plot_canvas.draw()
    figure, renderer, found = window.plot_figure, window.plot_canvas.get_renderer(), []
    for n, ax in enumerate(figure.axes):
        for m, other in enumerate(figure.axes):
            title, label = ax.title, other.yaxis.label
            if title.get_text().strip() and label.get_text().strip():
                a, b = title.get_window_extent(renderer), label.get_window_extent(renderer)
                if a.overlaps(b):
                    found.append(f'title {n} ({title.get_fontsize():.1f} points) and y label {m} ({label.get_fontsize():.1f} points)')
        box = ax.title.get_window_extent(renderer)
        if ax.title.get_text().strip() and (box.x0 < -1 or box.x1 > figure.bbox.x1 + 1):
            found.append(f'title {n} is cut off')
    return found


for kind in wanted_names:
    start(SETS[kind])
    for size in (1100, 700), (1280, 720), (1366, 768), (1536, 864):
        window.resize(*size)
        settle(window, .3)
        for page, title in ALL:
            for number, (a, b, azimuth) in enumerate([(0, 3, 0), (1, 3, 0), (2, 4, 0), (0, 3, 1)], 1):
                if title == RESIDUAL:
                    if number == 1:
                        hold(False)
                        button(window, page).click()
                        calm()
                        window.inline_analysis.phase_view.setCurrentIndex(window.inline_analysis.phase_view.findText(title))
                        settle(window, .05)
                    draw(a, b, azimuth, more=number > 1)
                elif number == 1:
                    show_view(page, title, a, azimuth)
                    if title.startswith('I/Q') and title not in ('I/Q trajectory', 'I/Q phase / delay compensation'):
                        choose_rows(window, 0, 3)
                        renew()
                elif title.startswith('I/Q') and title != 'I/Q trajectory':
                    continue
                else:
                    held(a, azimuth)
                found = list(dict.fromkeys(each for _ in range(3) for each in touching()))         # Another redraw can move them a little.
                say(not found, f'{kind}, {size[0]} x {size[1]}, {title}, {number}: {"; ".join(found) or "apart"}')
                if found and number in (3, 4) and kind != 'long':
                    save(f'touching {kind} {size[0]} {title} {number}')
                elif title == RESIDUAL and number == 4 and size[0] < 1300:
                    save(f'{kind} {size[0]} x {size[1]}, four curves')
print(bad, 'WRONG', flush=True)
leave(0)
