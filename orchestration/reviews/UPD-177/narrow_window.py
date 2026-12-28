"""UPD-177: the plot tools of GHOST's Geometry page, in windows of many widths and in every theme.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-177/narrow_window.py [PART …]        SEED=…  PICTURES=folder

widths       which plot tools are hidden at each width, and the least width at which all of them can be seen
tools        each tool with the mouse, in every theme: Zoom, Back, Forward, Pan, Home, Save, and the arrow when a tool is hidden
own          the same in GHOST's own window
margins      without Subplots nobody can widen the margins: do the labels of tiny, huge and shifted outlines fit?
random=N     N random steps: widths, themes, pages, files, tools and drags
"""
import os
from pathlib import Path
source = Path(__file__).resolve().parent.parent / 'UPD-166' / 'pages.py'
exec(compile(source.read_text(encoding='utf-8').split('\nstart()\nALL = ')[0].replace('Path(__file__)', f'Path({str(source)!r})'), str(source), 'exec'))
import logging
import random
from PySide6.QtCore import QEvent, QPoint, QTimer
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu, QPushButton, QToolButton

logging.getLogger('matplotlib.axes._base').setLevel(logging.ERROR)      # its remarks about equal scales
TOOLS = ['Home', 'Back', 'Forward', 'Pan', 'Zoom', 'Save']
WIDTHS = (1024, 1100, 1180, 1280, 1366, 1440, 1600, 1920)


def bar():
    return editor.toolbar


def tools():
    return {action.text(): bar().widgetForAction(action) for action in bar().actions() if action.text()}


def hidden():
    return [name for name, button in tools().items() if not button.isVisible()]


def arrow():
    return next((button for button in bar().findChildren(QToolButton) if button.objectName() == 'qt_toolbar_ext_button'), None)


def row():
    """The buttons that stand beside the plot tools, and whether their texts fit."""
    names = {'View': None, 'Measure': None, 'Fit': editor.btn_fit_all}
    for button in editor.findChildren(QToolButton):
        if button.text() in names:
            names[button.text()] = button
    return names


def cut_off():
    """Buttons of the row that are narrower than their text needs, or that leave their page."""
    bad = []
    for name, button in {**row(), **{name: button for name, button in tools().items() if button.isVisible()}}.items():
        left = button.mapTo(button.window(), QPoint(0, 0)).x()
        if not button.isVisible() or button.width() < button.minimumSizeHint().width() or left < 0 or left + button.width() > button.window().width():
            bad.append(name)
    return bad


def wide(width, height=650):
    top = editor.window()
    top.resize(width, height)
    pause(.12)
    return top.width()


def theme(name):
    window._apply_application_palette(name, persist=False)
    pause(.1)


# ---- the mouse on the plot ------------------------------------------------------

def view():
    ax = editor.canvas.ax
    return np.array([*ax.get_xlim(), *ax.get_ylim()])


def on_screen(x, y):
    """Where a point of the drawing stands on the canvas, in Qt's units."""
    canvas = editor.canvas
    px, py = canvas.ax.transData.transform((x, y))
    ratio = canvas.device_pixel_ratio
    return QPointF(px / ratio, canvas.height() - py / ratio)


def drag(one, other, steps=6):
    canvas = editor.canvas
    def send(kind, at, button, buttons):
        QApplication.sendEvent(canvas, QMouseEvent(kind, at, QPointF(canvas.mapToGlobal(at.toPoint())), button, buttons, Qt.NoModifier))
    send(QEvent.MouseMove, one, Qt.NoButton, Qt.NoButton)
    send(QEvent.MouseButtonPress, one, Qt.LeftButton, Qt.LeftButton)
    for k in range(1, steps + 1):
        send(QEvent.MouseMove, one + (other - one) * (k / steps), Qt.NoButton, Qt.LeftButton)
        pause(.01)
    send(QEvent.MouseButtonRelease, other, Qt.LeftButton, Qt.NoButton)
    pause(.05)


def from_arrow(name):
    """Choose a hidden tool in the menu of the arrow, with real clicks. Returns (its entries or None, what happened)."""
    seen, began = {}, time.monotonic()
    timer = QTimer()

    def look():
        now, menu = time.monotonic() - began, QApplication.activePopupWidget()
        if isinstance(menu, QMenu):
            seen.setdefault('opened', now)
            if now - seen['opened'] < .1:
                return
            timer.stop()
            entries = {action.text(): action for action in menu.actions() if action.text()}
            seen['entries'] = list(entries)
            if name in entries:
                QTest.mouseClick(menu, Qt.LeftButton, Qt.NoModifier, menu.actionGeometry(entries[name]).center())
            else:
                menu.close()
        elif 'opened' in seen:
            timer.stop()
            seen['closed by itself after'] = now - seen['opened']
        elif now > 1.5:
            timer.stop()
            seen['never opened'] = now
    timer.timeout.connect(look)
    timer.start(15)
    QTest.mouseClick(arrow(), Qt.LeftButton)            # stays here until the menu closes
    pause(2.5, lambda: not timer.isActive())
    what = ', '.join(f'{key} {value:.2f} s' if isinstance(value, float) else f'{key} {value}' for key, value in seen.items())
    return seen.get('entries'), f'{what}; active {type(QApplication.activeWindow()).__name__}, own menu {[action.text() for action in arrow().menu().actions() if action.text()] if arrow().menu() else None}'


def press(name):
    """A click on a tool. A hidden tool is in the menu of the arrow at the end of the bar."""
    button = tools()[name]
    if button.isVisible():
        button.click()
    else:
        gone = hidden()
        for attempt in range(3):                # another window that comes to the front closes the menu
            entries, what = from_arrow(name)
            if entries is not None:
                break
            print(f'      {name}: the arrow, attempt {attempt + 1}: {what}')
        if entries != gone:
            say(False, f'{name}: the menu of the arrow has {entries}, hidden are {gone}')
    pause(.05)


def same_view(one, other):
    return bool(np.allclose(one, other, rtol=0, atol=1e-6 * max(1e-12, np.ptp(one[:2]) + np.ptp(one[2:]))))


def marks():
    return {name for name, button in tools().items() if button.isChecked()}


def use_tools(name):
    """Zoom, Back, Forward, Pan, Home and Save one after the other. Returns what is wrong."""
    bad = []
    editor.canvas.draw()
    bar().update()                          # forgets the views of another window size
    pause(.05)
    first = view()
    x0, x1, y0, y1 = first
    box, ratio = editor.canvas.ax.get_window_extent(), editor.canvas.device_pixel_ratio
    dx, dy = 2 * ratio * (x1 - x0) / box.width, 2 * ratio * (y1 - y0) / box.height       # two pixels
    press('Zoom')
    if marks() != {'Zoom'}:
        bad.append(f'after Zoom {marks()} is marked')
    corners = (x0 + .3 * (x1 - x0), y0 + .25 * (y1 - y0)), (x0 + .7 * (x1 - x0), y0 + .8 * (y1 - y0))
    drag(on_screen(*corners[0]), on_screen(*corners[1]))
    zoomed = view()
    if not (zoomed[0] <= corners[0][0] + dx and zoomed[1] >= corners[1][0] - dx and zoomed[2] <= corners[0][1] + dy and zoomed[3] >= corners[1][1] - dy):
        bad.append(f'Zoom shows {zoomed}, not {corners}')
    if np.ptp(zoomed[:2]) * np.ptp(zoomed[2:]) >= .9 * np.ptp(first[:2]) * np.ptp(first[2:]):
        bad.append('Zoom did not enlarge')
    press('Back')
    if not same_view(view(), first):
        bad.append(f'Back shows {view()}, not {first}')
    press('Forward')
    if not same_view(view(), zoomed):
        bad.append(f'Forward shows {view()}, not {zoomed}')
    press('Pan')
    if marks() != {'Pan'}:
        bad.append(f'after Pan {marks()} is marked')
    middle = (zoomed[0] + zoomed[1]) / 2, (zoomed[2] + zoomed[3]) / 2
    drag(on_screen(*middle), on_screen(middle[0] + .2 * np.ptp(zoomed[:2]), middle[1]))
    moved = view()
    if not (moved[0] < zoomed[0] - .1 * np.ptp(zoomed[:2]) and abs(np.ptp(moved[:2]) - np.ptp(zoomed[:2])) < 1e-3 * np.ptp(zoomed[:2])):
        bad.append(f'Pan moved {zoomed} to {moved}')
    press('Pan')
    if marks():
        bad.append(f'{marks()} is still marked')
    press('Home')
    if not same_view(view(), first):
        bad.append(f'Home shows {view()}, not {first}')
    file = work / f'{name}.png'
    files.append(str(file))
    asked.clear()
    press('Save')
    if [kind for kind, _ in asked] != ['save']:
        bad.append(f'Save asked {asked}')
    if not file.is_file():
        bad.append('Save wrote nothing')
    else:
        from matplotlib.image import imread
        pixels = imread(file)
        if pixels.ndim != 3 or np.ptp(pixels[..., :3]) < .2:
            bad.append(f'Save wrote an empty picture {pixels.shape}')
    files.clear()
    return bad


def geometry_():
    ghost.setCurrentWidget(editor)
    editor.open_file(geo('ring', ring(.05, 24)))
    pause(.4)


def least(low=700, high=1920):
    """The least width of the window at which every tool can be seen (None: also not at `high`)."""
    if wide(high) and hidden():
        return None
    while high - low > 2:
        middle = (low + high) // 2
        got = wide(middle)
        if got > middle + 1:
            return got if not hidden() else high
        low, high = (middle, high) if hidden() else (low, middle)
    return high


# ---- the parts --------------------------------------------------------------------

def widths_():
    geometry_()
    say(list(tools()) == TOOLS, f'the plot tools are {list(tools())}')
    say([action.text() for action in page.toolbar.actions() if action.text()] == ['Home', 'Back', 'Forward', 'Pan', 'Zoom', 'Subplots', 'Customize', 'Save'], 'the Solver page has all of its tools')
    for name in APPLICATION_PALETTES:
        theme(name)
        found = {}
        for width in WIDTHS:
            got = wide(width)
            found[got] = hidden()
            shown = arrow()
            if bool(found[got]) != bool(shown and shown.isVisible()):
                say(False, f'{name}, {got} px: hidden {found[got]}, but the arrow is {"" if shown and shown.isVisible() else "not "}shown')
            if cut_off():
                say(False, f'{name}, {got} px: cut off {cut_off()}')
            if width in (1024, 1280):
                picture(f'{name.replace(" ", "_")}_{width}')
        print(f'      {name}: ' + '; '.join(f'{width} px: {", ".join(gone) or "all shown"}' for width, gone in found.items()))
        say(all(not gone for width, gone in found.items() if width >= 1280), f'{name}: all plot tools can be seen from 1280 px on; the least width is {least()} px')


def tools_():
    geometry_()
    for name in APPLICATION_PALETTES:
        theme(name)
        for width in (1024, 1280, 1600):
            wide(width)
            pause(.1)
            bad = use_tools(f'{name.replace(" ", "_")}_{width}')
            say(not bad, f'{name}, {width} px: Zoom, Back, Forward, Pan, Home and Save {bad or "work"}' + (f'; {", ".join(hidden())} from the arrow' if hidden() else ''))
            press('Home')


def own_():
    """GHOST's own window."""
    global editor, page, ghost
    from ghost_backend.ui.app import GhostMainWindow
    from PySide6.QtCore import QSettings
    own = GhostMainWindow(QSettings(str(work / 'own.ini'), QSettings.IniFormat))
    own.show()
    before = ghost, editor, page
    ghost = getattr(own, 'workspace', None) or own.centralWidget()
    editor, page = ghost.geometry_tab, ghost.solver_tab
    try:
        geometry_()
        if os.environ.get('FRONT'):
            from probe_kit import in_front
            print('      in front:', in_front(own))
        for width in (1024, 1280, 1600):
            got = wide(width)
            gone = hidden()
            bad = use_tools(f'own_{width}')
            say(not bad and not cut_off(), f"GHOST's own window, {got} px: hidden {gone or 'none'}; the tools {bad or 'work'}")
            press('Home')
        say(not hidden(), "GHOST's own window: nothing is hidden at 1600 px")
    finally:
        ghost, editor, page = before
        own.close()
        pause(.1)


def margins_():
    """The labels of the axes for outlines of every size, also far from the origin, whole and zoomed in."""
    ghost.setCurrentWidget(editor)
    outlines = {f'{size:g}': ring(size, 24) for size in (2e-5, 3e-4, .004, .05, .7, 9., 120., 1500., 23456.)}
    outlines |= {'flat': [(-5., 0.), (5., 0.), (5., .001), (-5., .001), (-5., 0.)], 'tall': [(0., -900.), (.5, -900.), (.5, 900.), (0., 900.), (0., -900.)],
                 'far away': ring(.05, 24, middle=(1234.5, -98765.4))}
    for name in ('Dark', 'Windows Classic'):
        theme(name)
        for width, height in ((1024, 650), (1280, 650), (1600, 900)):
            wide(width, height)
            for label, points in outlines.items():
                editor.open_file(geo('outline ' + label.replace('.', '_'), points))
                pause(.1)
                editor.btn_fit_all.click()
                for zoom in (1., .01):
                    ax, canvas = editor.canvas.ax, editor.canvas
                    if zoom != 1:
                        x0, x1, y0, y1 = view()
                        ax.set_xlim((x0 + x1) / 2 - zoom * (x1 - x0) / 2, (x0 + x1) / 2 + zoom * (x1 - x0) / 2)
                        ax.set_ylim((y0 + y1) / 2 - zoom * (y1 - y0) / 2, (y0 + y1) / 2 + zoom * (y1 - y0) / 2)
                    canvas.draw()
                    draw, paper = canvas.get_renderer(), canvas.fig.bbox
                    gone = []
                    for what, text in (('y label', ax.yaxis.label), ('x label', ax.xaxis.label), ('title', ax.title), ('y offset', ax.yaxis.get_offset_text()), ('x offset', ax.xaxis.get_offset_text())):
                        if text.get_text():
                            box = text.get_window_extent(draw)
                            over = max(paper.x0 - box.x0, box.x1 - paper.x1, paper.y0 - box.y0, box.y1 - paper.y1)
                            if over > 1:
                                gone.append(f'{what} {over:.0f} px outside')
                    ticks = [tick.get_window_extent(draw) for tick in ax.get_yticklabels() if tick.get_text()]
                    left = min((box.x0 for box in ticks), default=paper.x1)
                    if left < paper.x0 - 1:
                        gone.append(f'numbers {paper.x0 - left:.0f} px outside')
                    if gone:
                        say(False, f'{name}, {width} px, outline {label}{", zoomed in" if zoom != 1 else ""}: {gone}, numbers such as {[tick.get_text() for tick in ax.get_yticklabels()][1:2]}')
    say(True, 'all outlines looked at')


def random_(number):
    seed = int(os.environ.get('SEED', 1))
    dice = random.Random(seed)
    geometry_()
    made = {'ring': geo('ring', ring(.05, 24)), 'square': geo('square', ring(.2, 4)), 'half': geo('half', half_ring(.1, 16))}
    counts, there = {}, list(tools())
    for step in range(number):
        what = dice.choice(['width', 'width', 'theme', 'page', 'file', 'tool', 'tool', 'drag', 'drag', 'fit', 'menu', 'use'])
        counts[what] = counts.get(what, 0) + 1
        detail = ''
        if what == 'width':
            detail = wide(dice.randrange(900, 1900), dice.randrange(600, 1000))
        elif what == 'theme':
            detail = dice.choice(list(APPLICATION_PALETTES)); theme(detail)
        elif what == 'page':
            ghost.setCurrentWidget(page); pause(.05); ghost.setCurrentWidget(editor); pause(.05)
        elif what == 'file':
            detail = dice.choice(list(made)); editor.open_file(made[detail]); pause(.2)
        elif what == 'tool':
            detail = dice.choice(['Home', 'Back', 'Forward', 'Pan', 'Zoom']); press(detail)
        elif what == 'drag':
            box = editor.canvas.ax.get_window_extent()
            ratio = editor.canvas.device_pixel_ratio
            points = [QPointF((box.x0 + dice.uniform(.1, .9) * box.width) / ratio, editor.canvas.height() - (box.y0 + dice.uniform(.1, .9) * box.height) / ratio) for _ in range(2)]
            drag(*points)
        elif what == 'fit':
            editor.btn_fit_all.click(); pause(.05)
        elif what == 'menu':
            button = dice.choice([row()['View'], row()['Measure']])
            detail = button.text()
            button.menu().popup(button.mapToGlobal(QPoint(0, button.height()))); pause(.05); button.menu().close()
        else:
            for name in marks():
                press(name)
            editor.btn_fit_all.click(); pause(.05)
            bad = use_tools(f'random_{step}')
            if bad:
                say(False, f'step {step}: {bad}')
        gone = hidden()
        shown = arrow()
        bad = []
        if list(tools()) != there:
            bad.append(f'the tools are {list(tools())}')
        if bool(gone) != bool(shown and shown.isVisible()):
            bad.append(f'hidden {gone}, arrow {bool(shown and shown.isVisible())}')
        if gone and editor.window().width() >= 1280:
            bad.append(f'hidden {gone} at {editor.window().width()} px')
        if cut_off():
            bad.append(f'cut off {cut_off()}')
        mode = str(bar().mode).lower()
        if marks() != ({'Pan'} if 'pan' in mode else {'Zoom'} if 'zoom' in mode else set()):
            bad.append(f'marked {marks()} in the mode {mode!r}')
        if not np.isfinite(view()).all() or np.ptp(view()[:2]) <= 0:
            bad.append(f'the view is {view()}')
        if bad:
            say(False, f'step {step} ({what} {detail}): {bad}')
    say(not errors, f'{number} random steps (seed {seed}): {counts}; {len(errors)} errors')


start()
wanted = sys.argv[1:] or ['widths', 'tools', 'own', 'random=60']
for each in wanted:
    name, _, count = each.partition('=')
    print(f'--- {each}', flush=True)
    try:
        globals()[f'{name}_'](*([int(count)] if count else []))
    except Exception:
        say(False, traceback.format_exc())
said = [text for text in told if text[0] != 'question']
print('      message boxes:', said or 'none')
print(f'=== {wrong} WRONG, {len(errors)} errors', flush=True)
from probe_kit import leave
leave(bool(wrong or errors))
