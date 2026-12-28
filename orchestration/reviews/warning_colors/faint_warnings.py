"""Warnings and errors that have a color of their own, against what is behind them, in every theme, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python faint_warnings.py PICTURES [po] [plotting] [assembly] [combine]

po        PO Solver tab: the warning about the mesh, the one about a coated part, and the error above Solve
plotting  the line "Analysis unavailable" above the phase and polarization views, and the error in the settings of Sector Stats
assembly  the colored words that Display shows above the 3-D view, each by itself
combine   the colored texts in the window that Combine datasets opens: how a group is added, and a dataset without data

Each text is brought up as a user would, then the theme is changed while it stands there, and it is brought up again in that theme.
A contrast of 1 can't be seen. 4.5 is the least for normal letters in the usual accessibility rules (WCAG).
"""
import re
import sys
import traceback
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
for folder in 'UPD-093', 'UPD-073', 'UPD-063':
    sys.path.insert(1, str(HERE.parent / folder))
helpers = HERE.parent / 'UPD-024_to_028' / 'window.py'
exec(compile(helpers.read_text(encoding='utf-8'), str(helpers), 'exec'))
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QMessageBox, QPushButton
from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from hand import browse
from rocket import rocket

pictures = Path(sys.argv[1])
pictures.mkdir(parents=True, exist_ok=True)
parts, errors, bad = sys.argv[2:] or ['po', 'plotting', 'assembly', 'combine'], [], 0
sys.excepthook = lambda *all_of_it: errors.append(''.join(traceback.format_exception(*all_of_it))[-900:])
for kind in 'question', 'warning', 'information', 'critical':
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


def bright(color):
    color = QColor(color)
    linear = [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (color.redF(), color.greenF(), color.blueF())]
    return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]


def contrast(one, two):
    one, two = sorted((bright(one), bright(two)))
    return (two + .05) / (one + .05)


def drawn(label):
    """The color behind a text, and how much of it is there: most of what is seen where the text stands."""
    top = label.window()
    image = top.grab(label.rect().translated(label.mapTo(top, label.rect().topLeft()) - label.rect().topLeft())).toImage()
    seen = Counter(image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height()))
    return seen.most_common(1)[0][0], seen


def look(label, theme, what):
    if not label.isVisible() or not label.text().strip():
        say(False, f'{theme}, {what}: the text is not there')
        return
    own = re.search(r'(?<![-\w])color:\s*(#\w{6})', label.styleSheet())
    behind, seen = drawn(label)
    ink = own[1] if own else max(seen, key=lambda one: contrast(one, behind))
    value = contrast(ink, behind)
    say(value >= 4.5 and (own is None or own[1] in seen), f'{theme}, {what}: {ink} on {behind}, contrast {value:.1f} | {label.text()[:70]!r}')


def themes(bring_up, labels, shown, name):
    """Every text in every theme: brought up in it, and brought up before the theme changed."""
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        settle(window, .1)
        bring_up()
        settle(window, .1)
        for what, label in labels().items():
            look(label, theme, what)
        if theme in ('Dark', 'Windows Classic'):
            (shown() or window).grab().save(str(pictures / f'{name} {theme}.png'))
    for theme in ('Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        settle(window, .1)
        for what, label in labels().items():
            look(label, f'changed to {theme}', what)


def po():
    from GRIM_Backend.tests.test_assembly_mesh import write_stl
    from GRIM_Backend.tests.test_po_solver import enter_samples
    window.main_tabs.setCurrentWidget(window.po_solver)
    settle(window, .3)
    page = window.po_solver.workspace
    mesh = np.concatenate(list(rocket(.3).values()))
    write_stl(work / 'rocket.stl', mesh[mesh[:, :, 1].min(axis=1) > -1.1])        # open at the back
    write_stl(work / 'nose.stl', mesh[mesh[:, :, 1].min(axis=1) > 1.2] + 1.)      # beside the body
    browse(page, work / 'rocket.stl')
    page.units.setCurrentIndex(page.units.findData('meters'))
    settle(window, .5)
    print('PO Solver tab', flush=True)

    def bring_up():
        for entry, text in zip(page.axes.values(), ('40', '', '0')):
            enter_samples(entry, text)
        page.set_area(str(work / 'gone.stl'))
        page.set_area(str(work / 'nose.stl'))
        for _ in range(100):
            settle(window, .05)
            if page.area_hint.text() and 'Looking' not in page.area_hint.text():
                break
        page.solve_button.click()
    themes(bring_up, lambda: {'warning about the mesh': page.mesh_hint, 'warning about the coated part': page.area_hint, 'error': page.error}, lambda: None, 'PO Solver')


def plotting():
    from PySide6.QtCore import QTimer
    from GRIM_Backend.ui.sector_statistics_dialog import SectorStatisticsDialog
    window.main_tabs.setCurrentIndex(0)
    for name, first in ('turn', 0.), ('coarse', 5.):
        azimuths = np.arange(first, 360., 20.)
        field = np.exp(1j * np.arange(len(azimuths) * 21).reshape(len(azimuths), 1, 21, 1) / 7.)
        add(window, RcsGrid(azimuths, [0.], np.linspace(8., 12., 21), ['VV'], rcs=field, units=UNITS), name)
    window.btn_auto_plot.setChecked(False)
    choose_rows(window, 0, 1)
    window.list_az.clearSelection()
    window.list_az.item(3).setSelected(True)
    window.list_freq.selectAll()
    print('Plotting', flush=True)

    def bring_up():
        button(window, 'phase_analysis').click()
        settle(window, .2)
        analysis = window.inline_analysis
        analysis.phase_view.setCurrentIndex(analysis.phase_view.findText('Phase residual A − B'))
        settle(window, .2)
        analysis.refresh_button.click()
        settle(window, .2)
    themes(bring_up, lambda: {'line above the plot': window.inline_analysis.summary}, lambda: None, 'Plotting')
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        settle(window, .1)

        def inside():
            dialog = next(each for each in app.topLevelWidgets() if isinstance(each, SectorStatisticsDialog) and each.isVisible())
            dialog._show_error('Enter a start below the stop in row 1.')
            app.processEvents()
            look(dialog.error_label, theme, 'error in the settings of Sector Stats')
            dialog.reject()
        QTimer.singleShot(200, inside)
        window._show_sector_statistics_settings()


def assembly():
    index = next(n for n in range(window.main_tabs.count()) if window.main_tabs.tabText(n).startswith('Assembly'))
    window.main_tabs.setCurrentIndex(index)
    settle(window, .5)
    legend = next((label for label in window.findChildren(QLabel) if 'Points' in label.text() and 'Normals' in label.text()), None)
    if legend is None:
        print('Assembly: no color key since UPD-168'); return
    next(each for each in window.findChildren(QPushButton) if each.isVisible() and each.text() == 'Display').click()
    print('Assembly', flush=True)
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        settle(window, .1)
        if not legend.isVisible():
            say(False, f'{theme}: the colored words are not shown')
            continue
        behind, _seen = drawn(legend)
        for color, word in re.findall(r'color:(#\w{6})">(?:[^<\w]*)([^<]+)</span>', legend.text()):
            say(contrast(color, behind) >= 4.5, f'{theme}, {word}: {color} on {behind}, contrast {contrast(color, behind):.1f}')
        window.grab().save(str(pictures / f'Assembly {theme}.png'))


def combine():
    from PySide6.QtWidgets import QTreeWidget
    from GRIM_Backend.assembly import tree as module
    index = next(n for n in range(window.main_tabs.count()) if window.main_tabs.tabText(n).startswith('Assembly'))
    window.main_tabs.setCurrentIndex(index)
    settle(window, .3)
    next(each for each in window.findChildren(QPushButton) if each.isVisible() and each.text().startswith('Combine datasets')).click()
    settle(window, .3)
    tree = next(each for each in app.allWidgets() if isinstance(each, QTreeWidget) and each.isVisible())
    print('Combine datasets', [each.text() for each in tree.window().findChildren(QPushButton) if each.isVisible()], flush=True)
    top = tree.topLevelItem(0)
    for name in 'one', 'two', 'three', 'without data':
        item = tree._make_leaf(name) if name == 'without data' else module.QTreeWidgetItem([name, ''])
        item.setData(0, module._ROLE_TYPE, module._TYPE_LEAF if name == 'without data' else module._TYPE_BRANCH)
        (top.addChild if top is not None else tree.addTopLevelItem)(item)
    root = top if top is not None else tree.invisibleRootItem()
    items = [root.child(n) for n in range(root.childCount() - 4, root.childCount())]
    tree.expandAll()
    for item, mode in zip(items, module._MODE_LABEL):
        module._set_node_mode(item, mode)
    tree.clearSelection()
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        settle(window, .1)
        image = tree.viewport().grab().toImage()
        for item in items:
            column = 0 if item is items[3] else 1
            rect = tree.visualRect(tree.indexFromItem(item, column)).intersected(tree.viewport().rect())
            seen = Counter(image.pixelColor(x, y).name() for x in range(rect.left(), rect.right()) for y in range(rect.top(), rect.bottom()))
            behind, ink = seen.most_common(1)[0][0], item.foreground(column).color().name()
            say(contrast(ink, behind) >= 4.5 and ink in seen, f'{theme}, {item.text(column)}: {ink} on {behind}, contrast {contrast(ink, behind):.1f}')
        tree.window().grab().save(str(pictures / f'Combine datasets {theme}.png'))


window = open_window(1500, 900)
settle(window, .3)
for part in parts:
    globals()[part]()
for each in errors:
    say(False, 'an error: ' + each)
print(f'ALL: {bad} WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
leave(bool(bad))
