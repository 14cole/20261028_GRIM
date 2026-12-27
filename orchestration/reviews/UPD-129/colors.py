"""UPD-129: the texts of the Assembly tab that say what is to do or done, against what is behind them, in every theme.

    PYTHONPATH=orchestration/checks python colors.py CHECKOUT OUT [PICTURES]
"""
import re
import sys
from collections import Counter
from pathlib import Path

pictures = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
mine = Path(__file__).resolve().parent / 'body_axes.py'
exec(compile(mine.read_text(encoding='utf-8').split("with step('a body from a SENTRi table')")[0], str(mine), 'exec'))
source, open_window = probe.read_text(encoding='utf-8'), p.window


def window_in_windows_classic(*more, **options):
    """GRIM starts with this theme, so the Assembly tab is made after it was applied."""
    opened = open_window(*more, **options)
    opened._apply_application_palette('Windows Classic', persist=False)
    return opened


p.window = window_in_windows_classic
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QTableWidget

window.resize(1500, 900)
THEMES = None, 'Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'      # None: as GRIM started


def bright(color):
    linear = [(c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4) for c in (color.redF(), color.greenF(), color.blueF())]
    return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]


def contrast(one, two):
    one, two = sorted((bright(QColor(one)), bright(QColor(two))))
    return (two + .05) / (one + .05)


def drawn(widget, rect=None):
    """The color behind a text, and the drawn color that stands out most from it, both taken from a picture of the whole window."""
    rect, top = rect or widget.rect(), widget.window()
    image = top.grab(rect.translated(widget.mapTo(top, rect.topLeft()) - rect.topLeft())).toImage()
    seen = Counter(image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height()))
    behind = seen.most_common(1)[0][0]
    return behind, max(seen, key=lambda one: contrast(one, behind))


def look(host, theme):
    """Every visible text of its own color."""
    found = []
    for label in host.findChildren(QLabel):
        if label.isVisible() and label.text().strip() and (own := re.search(r'(?<![-\w])color:\s*(#\w{6})', label.styleSheet())):
            found.append((own[1], *drawn(label), 'label ' + label.text()[:60]))
    for table in host.findChildren(QTableWidget):
        for row in range(table.rowCount()) if table.isVisible() else ():
            for column in range(table.columnCount()):
                item = table.item(row, column)
                if item is not None and item.text().strip() and not item.isSelected() and item.foreground().style() != Qt.NoBrush:
                    found.append((item.foreground().color().name(), *drawn(table.viewport(), table.visualItemRect(item)), 'cell ' + item.text()[:30]))
    for own, behind, ink, what in dict.fromkeys(found):
        value = contrast(own, behind)
        say(value >= (4.5 if len(what.split(' ', 1)[1]) > 1 else 3.), f'{theme}: {what!r}: {own} on {behind}: contrast {value:.1f}, drawn {contrast(ink, behind):.1f}')
    return len(found)


def floating(dialog):
    """The window for a part whose points float over the body."""
    dialog.show()
    settle()
    look(dialog, theme + ', window')
    dialog.accept()
    return dialog.result()


with step('files'):
    sentri('s0.grim', SPOTS)

for theme in THEMES:
    with step(theme or 'as GRIM started'):
        if theme:
            window._apply_application_palette(theme, persist=False)
        theme = theme or 'started in Windows Classic'
        settle()
        panel.clear_all()
        settle()
        print('   ', look(panel, theme + ', empty'), 'texts')
        browse(panel.base_picker, 's0.grim')
        browse(panel.surface_picker, 'body.stl')
        choose(panel.surface_units, 'meters')
        choose(panel.coordinate_units, 'inches')
        add_copies('ball', 'ball.grim', copy_rows(PLACES, 'ball'))
        (p.work / 'off_copies.csv').write_text('name,x,y,z,nx,ny,nz\none,0,10,30,0,0,1\n')

        def answer(dialog):
            dialog.pickers['response'].set_path(str(p.work / 'wire.grim'))
            dialog.csv.set_path(str(p.work / 'off_copies.csv'))
            dialog.csv.editing_finished.emit()
            return floating(dialog)

        p.on_dialog['SolidDialog'] = answer
        panel.add_part_actions['piece'].trigger()
        settle()
        for part in panel.vehicle_parts():
            panel.show_part(part.kind, part.name)
            settle()
            print('   ', part.label, look(panel, theme), 'texts')
        if pictures:
            pictures.mkdir(parents=True, exist_ok=True)
            window.grab().save(str(pictures / f'colors {theme}.png'))

with step('the theme changes while the parts are shown'):
    for theme in 'Windows Classic', 'Dark', 'Windows Classic':
        window._apply_application_palette(theme, persist=False)
        settle()
        look(panel, theme + ', changed')

with step('the theme changes during a build'):
    panel.clear_all()
    settle()
    browse(panel.base_picker, 's0.grim')
    browse(panel.surface_picker, 'body.stl')
    choose(panel.surface_units, 'meters')
    choose(panel.coordinate_units, 'inches')
    add_copies('ball', 'ball.grim', copy_rows(PLACES, 'ball'))
    chosen = [part for part in panel.vehicle_parts() if part.label == 'ball'][0]
    panel.show_part(chosen.kind, chosen.name)
    settle()
    seen = lambda: (panel.parts_table.currentRow(), panel.build_button.isEnabled(), panel.build_button.text(), panel.next_step_label.text(), panel._selected_part)
    browse(panel.output_picker, 'themes.grim')
    failures.clear()
    panel.build_button.click()
    before = seen()
    for theme in ('Dark', 'Windows Classic', 'Dark') * 3:
        window._apply_application_palette(theme, persist=False)
        p.pump()
        if panel._thread is None:
            break
        say(seen() == before, f'{theme}: the build goes on, and nothing else changes: {seen()}' + ('' if seen() == before else f', before: {before}'))
    settle(lambda: 'themes' in dataset_names() or failures)
    say(not failures and 'themes' in dataset_names(), f'the vehicle is built: {failures}')
    say(panel.build_button.isEnabled() and panel._selected_part == (chosen.kind, chosen.name), f'afterward the button works again, and the part is still chosen: {seen()}')

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-1] if problem['trace'] else '')
print(f'{bad} WRONG', flush=True)
from probe_kit import leave
leave(1 if bad or p.problems else 0)
