"""FREDDY's one-line texts in the real window: the status line, and the line about the selected candidate of Inverse Design.

    python lines.py CHECKOUT OUT FILES

PICTURES=folder leaves pictures of the status bar in all four themes.
"""
import sys
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'UPD-178/in_window.py'
sys.argv[4:] = ['none']
exec(compile(source.read_text(encoding='utf-8').split("\nif 'layers' in wanted:")[0], str(source), 'exec'))
from PySide6.QtCore import QObject, QPoint
from PySide6.QtGui import QHelpEvent, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QToolTip

bar, line = gui.statusBar(), gui.status_label
long_text = 'Exported 1,801 rows: '
while line.fontMetrics().horizontalAdvance(long_text) < 1130:                       # too long for a window of 1000, short enough for 1366
    long_text += 'one more folder' + os.sep
long_text += 'x.csv'


class Paints(QObject):
    """Counts how often a widget is painted."""
    def __init__(self, *widgets):
        super().__init__()
        self.count = 0
        for widget in widgets:
            widget.installEventFilter(self)

    def eventFilter(self, _widget, event):
        self.count += event.type() == QEvent.Type.Paint
        return False


def shown(widget):
    """The picture of a widget, without its colors: where are letters?"""
    image = widget.grab().toImage().convertToFormat(QImage.Format.Format_Grayscale8)
    ground = image.pixel(image.width() - 1, 1)
    return image, [x for x in range(image.width()) if any(image.pixel(x, y) != ground for y in range(2, image.height() - 2))]


def hover(widget):
    """The text that a mouse over the widget brings up."""
    QToolTip.hideText()
    p.pump(lambda: not QToolTip.isVisible(), what='the hover text before')     # it goes with a delay
    QApplication.sendEvent(widget, QHelpEvent(QEvent.Type.ToolTip, QPoint(5, 5), widget.mapToGlobal(QPoint(5, 5))))
    text = QToolTip.text()
    QToolTip.hideText()
    return text


page('Impedance')
with part('the status line'):
    window.resize(1366, 728)
    p.pump()
    least = gui.minimumSizeHint().width(), window.minimumSizeHint().width()
    gui.status_var.set(long_text)
    p.pump()
    say((gui.minimumSizeHint().width(), window.minimumSizeHint().width()) == least, f'a long message leaves the least width of the window at {least}')
    for width in (1366, 1000, 1920):
        window.resize(width, 728)
        p.pump()
        line.grab()
        needed = line.fontMetrics().horizontalAdvance(long_text)
        cut = needed > line.contentsRect().width()
        say(line.geometry().right() <= bar.width() and hover(line) == (long_text if cut else ''),
            f'window {window.width()}: the line has {line.width()} of {bar.width()} dots, needs {needed}, {"is shortened, and hovering shows all of it" if cut else "stands whole, without a hover text"}')
    window.resize(1366, 728)
    p.pump()
    room, odd, states = line.contentsRect().width(), [], []
    edge = 'Exported 1,801 rows: '
    while line.fontMetrics().horizontalAdvance(edge) < room - 14:
        edge += 'i'
    for _ in range(14):                                     # letter by letter over the width of the line
        gui.status_var.set(edge)
        p.pump()
        line.grab()
        needed = line.fontMetrics().horizontalAdvance(edge)
        states.append(bool(line.toolTip()))
        if line.toolTip() not in ('', edge) or (needed <= room - 1 and states[-1]) or (needed >= room + 1 and not states[-1]):
            odd.append((needed, line.toolTip()[:20]))
        edge += 'i'
    say(not odd and states[0] is False and states[-1] is True, f'dots and hover text begin where the text is wider than the {room} dots: {odd}')
    window.resize(1000, 728)
    p.pump()
    gui.status_var.set('Exported 36 rows: R&D <b>coating</b> &1.csv')
    p.pump()
    image, columns = shown(line)
    whole = round(line.fontMetrics().horizontalAdvance(line.text()) * line.devicePixelRatioF())
    say(columns and abs(columns[-1] - columns[0] - whole) < 12 and line.height() <= bar.height(), f'signs such as & and < in a file name are shown as they are: {columns[-1] - columns[0] if columns else 0} of {whole} dots')
with part('painting'):
    for name in ('Impedance', 'Off Angle', 'Inverse Design'):
        page(name)
        gui.status_var.set(long_text)
        labels = [w for w in gui.findChildren(QLabel) if type(w).__name__ == 'ElidedLabel' and w.isVisible()]
        p.pump()
        paints = Paints(*labels)
        until = time.time() + 1.5
        while time.time() < until:
            app.processEvents()
            time.sleep(.01)
        say(paints.count <= 2 * len(labels), f'{name}: {len(labels)} such lines are painted {paints.count} times in 1.5 s without a change')
with part('a running job'):
    page('Impedance')
    stack(constant(4 - .4j, .1), sheet(300.), constant(9 - 1.5j, .05))
    gui.f_step_var.set('0.004')
    gui.uncertainty_var.set(True)
    gui.compute_btn.click()
    seen = []
    until = time.time() + 60
    while gui.job_is_running() and time.time() < until:
        app.processEvents()
        if gui.status_progress.isVisible() and line.isVisible():
            seen.append((line.text(), line.geometry().right(), gui.status_progress.geometry().left(), gui.status_progress.geometry().right() <= bar.width()))
            if len(seen) == 3:
                picture('status running', bar)
        time.sleep(.01)
    idle()
    say(seen and all(right_ < left and inside for _, right_, left, inside in seen), f'the bar of a running job stands beside the text, {len(seen)} looks: {seen[-1] if seen else None}')
    say(not gui.status_progress.isVisible() and line.text(), f'afterwards: {line.text()[:80]!r}')
    gui.uncertainty_var.set(False)
with part('the selected candidate'):
    page('Inverse Design')
    stack(constant(4 - .4j, .1, inv_t_min_in=.05, inv_t_max_in=.15, inv_t_accuracy_in=.05), sheet(300.), constant(9 - 1.5j, .05, inv_t_min_in=.03, inv_t_max_in=.07, inv_t_accuracy_in=.02))
    for name, value in dict(inv_target_start_var=8, inv_target_stop_var=12, inv_target_step_var=1, inv_angle_start_var=0, inv_angle_stop_var=30,
                            inv_angle_step_var=15, inv_requirement_db_var=-12, inv_top_n_var=6).items():
        getattr(gui, name).set(str(value))
    press(gui.inv_run_btn)
    label = gui.inv_selected_description
    for width in (1366, 1000, 1920):
        window.resize(width, 728)
        p.pump()
        label.grab()
        cut = label.fontMetrics().horizontalAdvance(label.text()) > label.contentsRect().width()
        say(bool(label.text()) and hover(label) == (label.text() if cut else ''), f'window {width}: {label.width()} dots for {label.fontMetrics().horizontalAdvance(label.text())}, hover {bool(hover(label))}')
if pictures:
    pictures.mkdir(parents=True, exist_ok=True)
    window.resize(1100, 728)
    page('Impedance')
    shots = []
    for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False)
        for text in ('Ready', long_text):
            gui.status_var.set(text)
            p.pump()
            shots.append(bar.grab())
    sheet_ = QPixmap(max(shot.width() for shot in shots), sum(shot.height() + 6 for shot in shots))
    sheet_.fill(Qt.magenta)
    painter, y = QPainter(sheet_), 0
    for shot in shots:
        painter.drawPixmap(0, y, shot)
        y += shot.height() + 6
    painter.end()
    sheet_.save(str(pictures / 'status bars.png'))
say(not told(), 'no message came up')
print(f'=== {right} right, {wrong} wrong', flush=True)
leave(0)
