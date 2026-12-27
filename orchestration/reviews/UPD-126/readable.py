"""UPD-126: can every text be read in every theme, whatever Windows is set to? All tabs, and the dialogs, messages, menus and lists that open from them.

    readable.py CHECKOUT            on GitHub's Windows machine: Windows set to light and to dark; elsewhere as it is

It changes the light or dark setting of Windows, so it refuses to run anywhere but on GitHub's machines (inner runs change nothing).
Contrast: 1 can't be seen, 3 is the least for large letters in the usual accessibility rules. Disabled texts are meant to be faint: 1.5.
"""
import base64
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CHECKS = HERE.parents[1] / 'checks'
# Would start a calculation, or close or empty something. Each opens no dialog of its own.
NEVER = 'quit exit close clear run start solve stop delete remove cancel undo redo plot update build'.split()


def inner(folder):
    from probe_kit import Probe, leave
    p = Probe('readable', paths=(), limit=1500)
    app = p.app()
    import numpy as np
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import QPoint, QRect, QTimer
    from scipy import ndimage
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.ui.palette import APPLICATION_PALETTES
    f, az = np.linspace(8., 12., 21), np.arange(-20., 21.)
    units = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'ghz', 'rcs_linear_quantity': 'sigma_3d', 'rcs_log_unit': 'dBsm', 'phase': 'rad'}
    k = 2 * np.pi * f / .299792458
    for number, name in enumerate(('one', 'two', 'three')):
        field = np.exp(2j * k[None, :] * (.1 + .05 * number) * np.cos(np.radians(az))[:, None])
        RcsGrid(az, [0., 5.], f, ['HH', 'VV'], rcs=np.repeat(np.repeat(field[:, None, :, None], 2, axis=1), 2, axis=3), units=units).save(str(p.work / f'{name}.grim'))
    seen, texts, bad, odd, pages, theme, where = set(), 0, {}, {}, [], '', ''

    def settle(seconds=.05):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(.003)

    def shine(rgb):
        c = np.asarray(rgb, float) / 255.
        return np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]

    def contrast(part):
        """Between the letters and what is behind them, or None if there are no letters to be seen."""
        flat = part.reshape(-1, 3)
        if len(flat) < 20:
            return None
        colors, counts = np.unique(flat >> 2, axis=0, return_counts=True)
        light = shine(np.minimum(255, colors * 4 + 2))
        behind = light[np.argmax(counts)]
        ratio = (np.maximum(light, behind) + .05) / (np.minimum(light, behind) + .05)
        other = ratio > 1.12
        if counts[other].sum() < 6:
            return None
        order = np.argsort(ratio[other])[::-1]
        share = np.cumsum(counts[other][order]) / counts[other].sum()
        return float(ratio[other][order][np.searchsorted(share, .10)])      # letters have soft edges: their strongest tenth

    def words(root):
        """Every text to be seen in a window: what, its place, whether it is enabled."""
        W = QtWidgets
        for w in [root, *root.findChildren(W.QWidget)]:
            if not w.isVisibleTo(root) or w.width() < 6 or w.height() < 6 or W.QWidget.window(w) is not W.QWidget.window(root) and w is not root:
                continue
            region = w.visibleRegion().boundingRect() if root.isVisible() else w.rect()
            if region.isEmpty():
                continue
            here, on = QRect(w.mapTo(root, QPoint(0, 0)), w.size()), w.isEnabled()

            def place(rect):
                inside = rect.intersected(region)
                return QRect(w.mapTo(root, inside.topLeft()), inside.size())
            full = w.rect().adjusted(3, 3, -3, -3)
            if isinstance(w, W.QLabel):
                if w.text().strip() and (w.pixmap() is None or w.pixmap().isNull()):
                    yield f'label {w.text()!r}', place(full), on
            elif isinstance(w, (W.QCheckBox, W.QRadioButton)):
                if w.text().strip():
                    yield f'choice {w.text()!r}', place(full.adjusted(18, 0, 0, 0)), on
            elif isinstance(w, W.QAbstractButton):
                if w.text().strip():
                    yield f'button {w.text()!r}', place(full.adjusted(2, 2, -2, -2)), on
            elif isinstance(w, W.QLineEdit):
                if w.text().strip() or w.placeholderText().strip():
                    yield f'entry {(w.text() or w.placeholderText())!r}', place(full), on and bool(w.text().strip())
            elif isinstance(w, W.QComboBox):
                if w.currentText().strip():
                    yield f'choice list {w.currentText()!r}', place(full.adjusted(2, 0, -22, 0)), on
            elif isinstance(w, W.QGroupBox):
                if w.title().strip():
                    wide, high = w.fontMetrics().horizontalAdvance(w.title()), w.fontMetrics().height()
                    yield f'group {w.title()!r}', place(QRect(4, 1, wide + 16, high)), on
            elif isinstance(w, W.QTabBar):
                for n in range(w.count()):
                    yield f'tab {w.tabText(n)!r}', place(w.tabRect(n).adjusted(6, 5, -6, -3)), on and w.isTabEnabled(n)
            elif isinstance(w, W.QMenuBar) or isinstance(w, W.QMenu):
                for action in w.actions():
                    if action.isVisible() and not action.isSeparator() and action.text().strip():
                        yield f'menu {action.text()!r}', place(w.actionGeometry(action).adjusted(4, 2, -14, -2)), on and action.isEnabled()
            elif isinstance(w, W.QStatusBar):
                if w.currentMessage().strip():
                    yield f'status {w.currentMessage()!r}', place(QRect(4, 3, min(w.width() - 30, w.fontMetrics().horizontalAdvance(w.currentMessage()) + 8), w.height() - 6)), on
            elif isinstance(w, W.QHeaderView) or isinstance(w, W.QAbstractItemView):
                pass
            elif isinstance(w.parentWidget(), W.QAbstractScrollArea) and w is w.parentWidget().viewport():
                view = w.parentWidget()
                if isinstance(view, W.QHeaderView):
                    for n in range(min(view.count(), 12)):
                        said = view.model().headerData(n, view.orientation()) if view.model() is not None else None
                        if not view.isSectionHidden(n) and str(said or '').strip():
                            at, size = view.sectionViewportPosition(n), view.sectionSize(n)
                            box = QRect(at, 0, size, w.height()) if view.orientation() == QtCore.Qt.Orientation.Horizontal else QRect(0, at, w.width(), size)
                            yield f'column title {said!r}', place(box.adjusted(3, 3, -4, -4)), on
                elif isinstance(view, W.QAbstractItemView):
                    model = view.model()
                    if model is None:
                        continue
                    for r in range(min(model.rowCount(view.rootIndex()), 6)):
                        for c in range(1 if isinstance(model, QtCore.QAbstractListModel) else min(model.columnCount(view.rootIndex()), 6)):
                            index = model.index(r, c, view.rootIndex())
                            said = index.data()
                            if str(said if said is not None else '').strip() and w.rect().intersects(view.visualRect(index)):
                                yield f'cell {str(said)!r}', place(view.visualRect(index).adjusted(3, 2, -3, -2)), on and bool(model.flags(index) & QtCore.Qt.ItemFlag.ItemIsEnabled)
                elif isinstance(view, (W.QPlainTextEdit, W.QTextEdit)):
                    if view.toPlainText().strip():
                        yield f'text {view.toPlainText()[:40]!r}', place(w.rect().adjusted(3, 3, -3, -3)), on

    def look(root, name, whole=False):
        """Contrast of every text of a window, and blocks of a bright color in a dark theme."""
        nonlocal texts
        image = root.grab().toImage().convertToFormat(QtGui.QImage.Format.Format_RGBX8888)
        ratio = image.devicePixelRatio()
        points = np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), -1, 4)[:, :image.width(), :3]
        for what, r, on in words(root):
            part = points[int(r.top() * ratio):int((r.bottom() + 1) * ratio), int(r.left() * ratio):int((r.right() + 1) * ratio)]
            value = contrast(part) if part.size else None
            if value is None:
                continue
            texts += 1
            if value < (3. if on else 1.5):
                bad.setdefault((theme, name), []).append((round(value, 2), what[:90], on))
        if APPLICATION_PALETTES[theme]['is_dark'] and not whole:
            marks, _ = ndimage.label(ndimage.binary_opening(points @ [.299, .587, .114] > 150, np.ones((4, 4))))
            for number, (rows, columns) in enumerate(ndimage.find_objects(marks), 1):
                area = int((marks[rows, columns] == number).sum())
                wide, high = columns.stop - columns.start, rows.stop - rows.start
                if area > 350 and area > .6 * wide * high:
                    odd.setdefault((theme, name), []).append(f'{wide} x {high} at {columns.start}, {rows.start} #' + ''.join(f'{v:02x}' for v in np.median(points[rows, columns][marks[rows, columns] == number], axis=0).astype(int)))
        if (theme, name) in bad or (theme, name) in odd or theme == 'Dark':
            pages.append((bool((theme, name) in bad or (theme, name) in odd), theme, name, image.copy()))

    def collect(dialog, *_):
        """In place of exec: shows the dialog, looks at it, and answers no."""
        title = QtWidgets.QWidget.windowTitle(dialog) if not isinstance(dialog, QtWidgets.QMessageBox) else f'{dialog.windowTitle()}: {dialog.text()[:40]}'
        name = f'{type(dialog).__name__} "{p._mask(title)}"'
        if (theme, name) not in seen:
            seen.add((theme, name))
            dialog.setModal(False)
            dialog.show()
            settle(.12)
            look(dialog, name)
            for box in dialog.findChildren(QtWidgets.QComboBox)[:3]:
                popup(box, name)
            dialog.hide()
        return 0 if not isinstance(dialog, QtWidgets.QMessageBox) else int(QtWidgets.QMessageBox.StandardButton.Cancel.value)

    def popup(box, name):
        if not box.isVisible() or not box.isEnabled() or not box.count():
            return
        key = (theme, 'list', name, box.objectName() or box.itemText(0))
        if key in seen:
            return
        seen.add(key)
        box.showPopup()
        settle(.05)
        look(QtWidgets.QWidget.window(box.view()), f'list of {name}: {box.currentText()[:30]!r}')
        box.hidePopup()
        settle(.02)

    def menus():
        """Looks at an open menu and closes it. PySide always runs Qt's own QMenu.exec, so a timer does it from inside."""
        menu = app.activePopupWidget()
        if isinstance(menu, QtWidgets.QMenu):
            name = 'menu ' + '/'.join(a.text() for a in menu.actions() if a.text())[:60]
            if (theme, name) not in seen:
                seen.add((theme, name))
                look(menu, name)
            for action in menu.actions():
                if action.menu() and action.isEnabled() and (theme, action.text()) not in seen:
                    seen.add((theme, action.text()))
                    action.menu().popup(menu.mapToGlobal(QPoint(menu.width(), 0)))
                    settle(.03)
                    look(action.menu(), f'menu {action.text()}')
                    action.menu().close()
            menu.close()
        elif menu is not None:
            menu.close()

    D, M = QtWidgets.QDialog, QtWidgets.QMessageBox
    D.exec = collect
    M.exec = collect

    def message(icon):
        def show(parent=None, title='', text='', *_, **__):
            collect(M(icon, str(title), str(text), M.StandardButton.Ok | M.StandardButton.Cancel, parent))
            return M.StandardButton.Cancel
        return staticmethod(show)
    for kind in ('information', 'warning', 'critical', 'question'):
        setattr(M, kind, message(getattr(M.Icon, kind.capitalize())))
    for kind, empty in (('getText', ('', False)), ('getItem', ('', False)), ('getInt', (0, False)), ('getDouble', (0., False)), ('getMultiLineText', ('', False))):
        def ask(parent=None, title='', label='', *_, empty=empty, **__):
            dialog = QtWidgets.QInputDialog(parent)
            dialog.setWindowTitle(str(title)), dialog.setLabelText(str(label))
            collect(dialog)
            return empty
        setattr(QtWidgets.QInputDialog, kind, staticmethod(ask))
    for kind, empty in (('getOpenFileName', ('', '')), ('getOpenFileNames', ([], '')), ('getSaveFileName', ('', '')), ('getExistingDirectory', '')):
        setattr(QtWidgets.QFileDialog, kind, staticmethod(lambda *_, empty=empty, **__: empty))
    QtWidgets.QColorDialog.getColor = staticmethod(lambda *_, **__: QtGui.QColor())
    QtGui.QDesktopServices.openUrl = staticmethod(lambda *_: True)
    timer = QTimer()
    timer.timeout.connect(menus)
    timer.start(40)

    w = p.window()
    w.resize(1500, 900)
    w._handle_files_dropped([str(path) for path in sorted(p.work.glob('*.grim'))])
    p.pump(lambda: w.table.rowCount() == 3 and not w._background_job_active())
    print(f'   style {app.style().objectName()}, color scheme {app.styleHints().colorScheme().name}', flush=True)
    tabs, pressed = w.main_tabs, 0

    def pick():
        """The three files that were opened, not what the buttons made of them."""
        w.table.clearSelection()
        model, S = w.table.selectionModel(), QtCore.QItemSelectionModel.SelectionFlag
        for row in range(min(3, w.table.rowCount())):
            model.select(w.table.model().index(row, 0), S.Select | S.Rows)
    for theme, colors in APPLICATION_PALETTES.items():
        began = time.time()
        w._apply_application_palette(theme, persist=False)
        for number in range(tabs.count()):
            tabs.setCurrentIndex(number)
            settle(.4)
            where = tabs.tabText(number).strip('*')
            page = tabs.widget(number)
            if where == 'Plotting':
                pick()
                for listing in (w.list_pol, w.list_elev, w.list_az, w.list_freq):
                    listing.selectAll()
                for button in page.findChildren(QtWidgets.QToolButton):
                    if button.text() == 'Dataset Operations' and button.isVisible() and not button.isChecked():
                        button.click()
                settle(.2)
            look(w, f'the {where} tab', whole=where == 'PPT')
            for box in page.findChildren(QtWidgets.QComboBox):
                popup(box, where)
            for button in page.findChildren(QtWidgets.QAbstractButton):
                try:
                    said = button.text().replace('&', '').strip()
                    first = (said.lower().split() or [''])[0].strip('.…')
                    if not button.isEnabled() or not button.isVisibleTo(page) or first in NEVER or button.isCheckable() and first != 'plot' or not (said or isinstance(button, QtWidgets.QToolButton)):
                        continue
                    button.click()
                    pressed += 1
                    settle(.01)
                    if w._background_job_active():
                        try:
                            p.pump(lambda: not w._background_job_active(), timeout=15)
                        except TimeoutError:
                            print(f'   {theme}, {where}: still busy 15 s after {said!r}:', w.status.currentMessage()[:120], flush=True)
                    if where == 'Plotting' and [index.row() for index in w.table.selectionModel().selectedRows()] != [0, 1, 2]:
                        pick()
                except RuntimeError:            # a button that is gone
                    continue
        for menu in w.menuBar().actions():
            if menu.menu():
                menu.menu().popup(w.mapToGlobal(QPoint(100, 100)))
                settle(.15)
        # Dialogs that need more than a click.
        from GRIM_Backend.ui import image_comparison
        for make in (lambda: image_comparison.ImageComparisonDialog(w),):
            try:
                collect(make())
            except Exception as error:
                print('   not opened:', repr(error)[:200])
        told = sum(1 for each in seen if each[0] == theme)
        print(f'   {theme}: {told} dialogs, messages, menus and lists; {time.time() - began:.0f} s', flush=True)
    timer.stop()
    print(f'   {pressed} clicks, {texts} texts measured', flush=True)
    for (which, name), entries in bad.items():
        print(f'   FAINT {which}, {name[:80]}: ' + '; '.join(f'{v} {what}{"" if on else " (disabled)"}' for v, what, on in sorted(entries)[:7]) + (f'; and {len(entries) - 7} more' if len(entries) > 7 else ''))
    for (which, name), entries in odd.items():
        print(f'   BRIGHT {which}, {name[:80]}: ' + '; '.join(entries[:6]))
    told = set()
    for problem in p.problems:
        trace = [line.strip() for line in problem.get('trace', '').splitlines() if line.strip().startswith('File ')]
        own = [line for line in trace if 'TREE' in line][-3:] + trace[-1:]
        if (problem['error'], *own) not in told:
            told.add((problem['error'], *own))
            print('   PROBLEM', problem['where'], problem['error'][:200], '|', ' <- '.join(line[-140:] for line in reversed(own)))
    folder.mkdir(parents=True, exist_ok=True)
    names, number = [], 0
    for flagged, which, name, image in sorted(pages, key=lambda page: not page[0]):
        file = folder / f'{"0_flagged" if flagged else "1_fine"}_{number:03d}.png'
        image.save(str(file))
        names.append(f'{file.name}\t{which}\t{name}')
        number += 1
    (folder / 'names.txt').write_text('\n'.join(names), encoding='utf-8')
    leave(0)


def show(path, quality=80):
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImage
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    QImage(str(path)).save(buffer, 'JPG', quality)
    text = base64.b64encode(bytes(data)).decode()
    print('PICTURE', f'{path.parent.name}_{path.stem}.jpg'.replace(' ', '_'))
    print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)


def sheets(folder, kind, most=4):
    """All dialogs on a few large pictures."""
    import numpy as np
    from matplotlib.image import imread, imsave
    files = [f for f in sorted(folder.glob(f'{kind}_*.png'))]
    pictures = [imread(f)[..., :3] for f in files]
    pictures = [each for each in pictures if each.shape[1] < 1400]         # the tabs are in other scripts
    sheet, sheets_, x, y, row = np.ones((2000, 2400, 3), np.float32) * .5, [], 0, 0, 0
    for each in pictures:
        each = each[:1200, :1200]
        if x + each.shape[1] > sheet.shape[1]:
            x, y, row = 0, y + row + 6, 0
        if y + each.shape[0] > sheet.shape[0]:
            sheets_.append(sheet)
            sheet, x, y, row = np.ones((2000, 2400, 3), np.float32) * .5, 0, 0, 0
        sheet[y:y + each.shape[0], x:x + each.shape[1]] = each
        x, row = x + each.shape[1] + 6, max(row, each.shape[0])
    sheets_.append(sheet)
    for number, each in enumerate(sheets_[:most]):
        file = folder / f'sheet_{kind}_{number}.png'
        imsave(file, np.clip(each, 0, 1))
        show(file, 70)


if len(sys.argv) > 3:                       # readable.py CHECKOUT OUT inner FOLDER
    try:
        inner(Path(sys.argv[4]))
    except Exception:
        import traceback
        print(traceback.format_exc()[-3000:], flush=True)
        os._exit(3)
if os.name == 'nt' and os.environ.get('GITHUB_ACTIONS') != 'true':
    sys.exit('This changes the light or dark setting of Windows. It only runs on the machines of GitHub.')
work = Path(os.environ.get('KEEP') or tempfile.mkdtemp())
for system in ('light', 'dark') if os.name == 'nt' else ('this machine',):
    if os.name == 'nt':
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
            for name in ('AppsUseLightTheme', 'SystemUsesLightTheme'):
                winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(system == 'light'))
    folder, began = work / system.replace(' ', '_'), time.monotonic()
    done = subprocess.run([sys.executable, '-W', 'ignore', __file__, str(tree), str(work / 'out'), 'inner', str(folder)], cwd=tempfile.mkdtemp(), timeout=1500, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          env=dict(os.environ, PYTHONIOENCODING='utf-8', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST')))),
                          text=True, encoding='utf-8', errors='replace')
    print(f'=== Windows set to {system} ({time.monotonic() - began:.0f} s, ended with {done.returncode})')
    print('\n'.join(line[:900] for line in done.stdout.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'plugin does not support' not in line and 'findfont' not in line), flush=True)
    if os.name == 'nt' and folder.is_dir():
        sheets(folder, '0_flagged')
        sheets(folder, '1_fine', most=2)
