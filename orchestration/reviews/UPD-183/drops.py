"""UPD-183 in the real window: material files are dragged over the PO Solver tab of the example rocket, and dropped.

    python drops.py CHECKOUT OUT [part ...]                 SEED=1  MANY=60  START=theme  PICTURES=folder

The drags are sent to the window as Qt gets them from the system: in, a move, another widget, out again, or a drop. The truth for the view
is its own picture: every block gets a pure color, so the pixel under the pointer tells which block a person sees there. The truth for the
lines is where they stand.

random    MANY drags of material files over the whole window. At each stop: is it taken, what is pointed out, and at the end, what changed?
turned    the same from other sides, zoomed in, with a block hidden, with a coated part, and with a body without blocks
other     other files on the same places: a mesh, a result, a table, a dielectric, a folder, a link, two files at once
all       the line All blocks: what it shows, and what a choice there changes, by mouse and keyboard, and what is remembered
folders   where the file window starts
kinds     2,000 random files: a material is exactly what the solver's reader takes for one
looks     four themes at three sizes: is every entry seen without a scroll bar, can "Mixed" be read?
solve     dropped materials give the same numbers as chosen ones, and a run that goes on keeps its own
"""
import itertools
import os
import random
import re
import sys
import time
from pathlib import Path

from probe_kit import Probe, leave

p = Probe('drops', paths=('tools/GHOST', 'tools/FREDDY'), limit=500)
import numpy as np
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QColor, QDragEnterEvent, QDragLeaveEvent, QDragMoveEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QComboBox, QFileDialog, QScrollArea, QStyle, QStyleOptionComboBox

wanted = sys.argv[3:] or ['random', 'turned', 'other', 'all', 'folders', 'kinds', 'looks', 'solve']
SEED, MANY = int(os.environ.get('SEED') or 1), int(os.environ.get('MANY') or 60)
pictures = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
chance = random.Random(SEED)
right = wrong = 0
started = time.time()
COPY, MOVE, NONE = Qt.DropAction.CopyAction, Qt.DropAction.MoveAction, Qt.DropAction.IgnoreAction
EXPLORER = COPY | MOVE | Qt.DropAction.LinkAction
METAL = 'Metal (PEC)'
HEAD = 'frequency_hz,resistance_ohm,reactance_ohm\n'
ROWS = ''.join(f'{f}e9,{40 + 9 * f},{60 + 5 * f}\n' for f in range(1, 21))


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    print(f'{"ok   " if good else "WRONG"} {text}', flush=True)


def picture(name):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        window.grab().save(str(pictures / f'{name}.png'))


def pause(seconds):
    end = time.time() + seconds
    while time.time() < end:
        p.pump()
        time.sleep(.005)


files = p.work / 'coatings'
files.mkdir()
example = p.tree / 'GRIM_Backend/po/example'
rocket = p.work / 'rocket.exo'
rocket.write_bytes((example / 'rocket.exo').read_bytes())
for name in ('ram', 'foam', 'paint', 'tile'):
    (files / f'{name}.csv').write_text(HEAD + ROWS, encoding='utf-8')
RAM, FOAM, PAINT, TILE = (str(files / f'{name}.csv') for name in ('ram', 'foam', 'paint', 'tile'))

window = p.window()
window._confirm_python_script_close = lambda *_: True
if os.environ.get('START'):
    window._apply_application_palette(os.environ['START'], persist=False)
window.resize(1550, 900)
window.main_tabs.setCurrentWidget(window.po_solver)
p.pump()
page = window.po_solver.workspace
page.resize(page.size())
listed, canvas = page.materials, page.canvas
has_all = hasattr(listed, '_of_all')            # the version before has no such line


def enter(mesh):
    page.mesh._choose(str(mesh))                # as the file window does
    p.pump(lambda: page._survey is not None and not page._reading() and not page._look.isActive(), what='the mesh')
    canvas.draw()
    p.pump()


class Drag:
    """A drag from another program, as QGuiApplicationPrivate::processDrag passes it on to the window."""

    def __init__(self, *paths, shift=False, possible=EXPLORER):
        self.data = QMimeData()
        self.data.setUrls([path if isinstance(path, QUrl) else QUrl.fromLocalFile(str(path)) for path in paths])
        self.rest = possible, self.data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ShiftModifier if shift else Qt.KeyboardModifier.NoModifier
        self.inside, self.agreed, self.place = False, NONE, None

    def move(self, place):
        """Whether a drop could be made at this place of the window."""
        handle, self.place = window.windowHandle(), place
        if not self.inside:
            self.inside, event = True, QDragEnterEvent(place, *self.rest)
            p.app().sendEvent(handle, event)
            self.agreed = event.dropAction() if event.isAccepted() else NONE
        event = QDragMoveEvent(place, *self.rest)
        if self.agreed != NONE:
            event.setDropAction(self.agreed)
            event.accept()
        p.app().sendEvent(handle, event)
        self.agreed = event.dropAction() if event.isAccepted() else NONE
        return self.agreed != NONE

    def leave(self):
        if self.inside:
            p.app().sendEvent(window.windowHandle(), QDragLeaveEvent())
        self.inside, self.agreed = False, NONE

    def drop(self):
        """Let it go. Where nothing takes it, the system tells the window that the drag has left. Returns what the source is told."""
        if self.agreed == NONE:
            self.leave()
            return NONE
        event = QDropEvent(QPointF(self.place), *self.rest)
        event.setDropAction(self.agreed)
        p.app().sendEvent(window.windowHandle(), event)
        self.inside = False
        return event.dropAction() if event.isAccepted() else NONE


# ---- what a person sees ----------------------------------------------------

PURE = {'red': '#ff0000', 'green': '#00ff00', 'blue': '#0000ff'}


def paint_blocks(skins):
    """Give the blocks these materials, each in a pure color, and learn from the picture where each is seen."""
    colors = dict(zip(dict.fromkeys(skins.values()), PURE.values()))
    listed.use(skins)
    listed.repaint_as({'given': {}, 'picked': colors})
    listed.painted.emit()
    canvas.draw()
    p.pump()
    image = np.asarray(canvas.buffer_rgba())[..., :3].astype(float)
    top = image.max(axis=2)
    pure = (top > 60) & (np.sort(image, axis=2)[..., 1] < .35 * top)
    seen = np.where(pure, image.argmax(axis=2), -1)
    owner = {list(PURE.values()).index(color): key for key, file in skins.items() for color in [colors[file]]}
    return seen, owner


def in_the_view(seen, owner, at):
    """(The key of) the block at this place of the canvas, () beside all of them, None where that can't be told (an edge, a dot, a label)."""
    ratio = canvas.device_pixel_ratio
    x, y = int((at.x() + .5) * ratio), int((at.y() + .5) * ratio)
    around = seen[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4]
    if around.size == 0 or np.ptp(around):
        return None
    if around[0, 0] < 0:                                # the ground, or a label or dot over a block
        wide = seen[max(y - 14, 0):y + 15, max(x - 14, 0):x + 15]
        return () if wide.max() < 0 else None
    return owner[int(around[0, 0])],


def truth(place, seen, owner, free):
    """The blocks that a material would coat at this place of the window, () for none, None where that can't be told."""
    under = window.childAt(place)
    if under is None or not page.isAncestorOf(under):
        return 'elsewhere'
    if listed.isAncestorOf(under) or under is listed:
        y = listed.mapFrom(window, place).y()
        lines = [(free, listed._of_all)] if has_all and listed._of_all else []
        lines += [((key,) if key in free else (), (listed._squares[key], listed._names[key], listed._choices[key], listed._eyes[key])) for key in listed._names]
        for keys, widgets in lines:
            if min(each.geometry().top() for each in widgets) <= y <= max(each.geometry().bottom() for each in widgets):
                return tuple(keys)
        return None
    if under is canvas:
        block = in_the_view(seen, owner, canvas.mapFrom(window, place))
        return None if block is None else tuple(key for key in block if key in free)
    return ()


def pointed_out():
    return tuple(key for key, name in listed._names.items() if name.isChecked())


def some_places(count, seen=None):
    """Places of the window: half of them on the blocks as they are seen now, the others over the view, the list of materials, or anywhere."""
    colored = None if seen is None else np.argwhere(seen >= 0)
    for _ in range(count):
        if colored is not None and len(colored) and chance.random() < .5:
            y, x = colored[chance.randrange(len(colored))] / canvas.device_pixel_ratio
            yield canvas.mapTo(window, QPoint(int(x), int(y)))
            continue
        on = chance.choice([canvas, listed, listed, window])
        corner = on.mapTo(window, QPoint(0, 0))
        yield corner + QPoint(chance.randrange(on.width()), chance.randrange(on.height()))


def group_of(key):
    """The part of the picture that belongs to this line."""
    return f'block/{key}' if page._has_blocks() else 'coated area' if page.area else None


def random_drags(count, what, free=None):
    """Drags of one material file, compared at every stop with what a person sees."""
    keys = list(listed.lines())
    free = tuple(keys) if free is None else free
    stops = told = drops = bad = 0
    reached, rejected, unknown = {}, 0, 0
    for number in range(count):
        skins = dict(zip(keys, chance.sample(['', RAM, FOAM], k=min(3, len(keys)))))
        skins.update({key: '' for key in keys if key not in free})
        if len(keys) == 2 and len(set(skins.values())) < 2:
            skins[free[0]] = RAM
        seen, owner = paint_blocks(skins)
        before = chance.choice([(), *((key,) for key in keys)])
        listed.select(*before) if before or has_all else listed.select(None)
        marked = canvas._marked_group
        file = chance.choice([PAINT, TILE, RAM, FOAM])
        drag, rows = Drag(file, shift=chance.random() < .3), window.table.rowCount()
        dialogs = len(p.dialogs)
        for place in some_places(chance.randint(1, 5), seen):
            expected = truth(place, seen, owner, free)
            taken = drag.move(place)
            stops += 1
            if chance.random() < .15:
                drag.leave()
                if (pointed_out(), canvas._marked_group) != (before, marked):
                    bad += 1
                    say(False, f'{what} {number}: after the drag left, {pointed_out()} is pointed out, not {before}')
                taken = drag.move(place)
            if expected == 'elsewhere' or expected is None:
                unknown += 1
                continue
            told += 1
            here = pointed_out(), canvas._marked_group
            if expected and pictures and number < 2:
                canvas.draw()
                picture(f'{what}_{number}_{"_".join(expected) or "whole"}'.replace(' ', '_').replace(',', '').replace('.', '_'))
            wish = (expected, group_of(expected[0]) if len(expected) == 1 else None) if expected else (before, marked)
            if (taken, here) != (bool(expected), wish) or taken and drag.agreed != COPY:
                bad += 1
                say(False, f'{what} {number}: at {place.toTuple()} expected {expected}, taken {taken} ({drag.agreed}), pointed out {here}, wish {wish}')
        if expected == 'elsewhere' and chance.random() < .9:
            drag.leave()
            continue
        if chance.random() < .15:
            drag.leave()
            expected, given = (), NONE
        elif expected == 'elsewhere':
            drag.leave()
            continue
        else:
            given = drag.drop()
        p.pump()
        if expected is None:
            continue
        drops += 1
        now = {key: listed.files.get(key) or '' for key in keys}
        wish = {**skins, **dict.fromkeys(expected, file)}
        fine = now == wish and (pointed_out(), canvas._marked_group) == (before, marked) and window.table.rowCount() == rows and len(p.dialogs) == dialogs and (
            given == (COPY if expected else NONE)) and Path(file).is_file() and not page.error.isVisible()
        for key in expected:
            reached[key] = reached.get(key, 0) + 1
        rejected += not expected
        if not fine:
            bad += 1
            say(False, f'{what} {number}: dropped {Path(file).name} for {expected}: {[(key, Path(name).name) for key, name in now.items() if name != wish[key]]}, told {given}, '
                       f'pointed out {pointed_out()} (before {before}), datasets {window.table.rowCount() - rows}, dialogs {p.dialogs[dialogs:]}, error {page.error.text()!r}')
    say(not bad and drops and told > stops // 3, f'{what}: {count} drags with {stops} stops, {told} of them clear to a person; {drops} ends: coated {reached}, refused or left {rejected}')


if {'random', 'turned', 'other', 'all', 'folders', 'looks', 'solve'} & set(wanted):
    enter(rocket)
    page._choose_units('inches')
    canvas.draw()
    BLOCKS = list(listed.lines())
    print(f'{p.tree.name}: blocks {BLOCKS}, {window.width()} x {window.height()}, {canvas.device_pixel_ratio:g} times the size', flush=True)

if 'random' in wanted:
    random_drags(MANY, 'rocket')
    picture('rocket')

if 'turned' in wanted:
    for elev, azim, zoom in ((70, 200, 1), (-20, 75, 1), (12, -40, .5)):
        canvas.axes.view_init(elev, azim)
        limits = canvas._limits()
        middle = limits.mean(axis=1, keepdims=True)
        canvas._set_limits(middle + zoom * (limits - middle))
        random_drags(MANY // 3, f'seen from {elev}, {azim}, {1 / zoom:g} times as near')
        canvas._set_limits(limits)
    hidden = BLOCKS[len(BLOCKS) // 2]
    listed.show_line(hidden, False)
    free = tuple(BLOCKS)
    random_drags(MANY // 3, f'{hidden} hidden')
    picture('hidden')
    listed.show_line(hidden, True)
    # a body of one block, and one of which only a part is coated
    from GRIM_Backend.geometry.surface import read_surface_mesh
    from GRIM_Backend.tests.test_assembly_features import write_stl
    triangles = np.asarray(read_surface_mesh(str(rocket)), float)
    write_stl(p.work / 'body.stl', triangles)
    along = triangles.mean(axis=1)
    axis = int(np.argmax(np.ptp(along, axis=0)))
    front = along[:, axis] > np.quantile(along[:, axis], .7)
    write_stl(p.work / 'front.stl', triangles[front])
    enter(p.work / 'body.stl')
    listed.use({'': ''})
    random_drags(MANY // 3, 'a body without blocks')
    page.set_area(str(p.work / 'front.stl'))
    p.pump(lambda: not page._look.isActive(), what='the coated part')
    print(f'     {page.area_hint.text()!r}, lines {listed.lines()}', flush=True)
    random_drags(MANY // 2, 'a coated part', free=('',))
    picture('part')
    page.set_area('')
    enter(rocket)

if 'other' in wanted:
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.tests.test_assembly_features import box, write_stl
    write_stl(p.work / 'box.stl', box((1., 3., .5)))
    table = p.work / 'table.csv'
    table.write_text('azimuth,frequency,rcs\n0,10,1\n1,10,2\n')
    dielectric = p.work / 'foam_core.csv'
    dielectric.write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n1e9,2,0,1,0\n2e9,2,0,1,0\n')
    plain = p.work / 'plain.grim'
    RcsGrid([0., 1.], [0.], [1.], ['VV'], np.ones((2, 1, 1, 1), complex), units=dict(azimuth='deg', elevation='deg', frequency='GHz')).save(str(plain))
    (p.work / 'folder.csv').mkdir()
    (p.work / 'empty.csv').write_text('')
    asked = []
    p.on_dialog.update({name: lambda dialog, name=name: (asked.append(name), 0)[1] for name in ('CsvLabelDialog', 'CsvColumnDialog', 'ColumnLabelDialog', 'CsvImportDialog')})
    seen, owner = paint_blocks(dict(zip(BLOCKS, ['', RAM, FOAM])))
    block = next(place for place in some_places(4000, seen) if window.childAt(place) is canvas and truth(place, seen, owner, tuple(BLOCKS)))
    line = listed.choice(BLOCKS[0]).mapTo(window, listed.choice(BLOCKS[0]).rect().center())
    beside = page.solve_button.mapTo(window, page.solve_button.rect().center())
    link = QUrl('https://example.com/ram.csv')
    cases = dict(two=(RAM, FOAM), table=(table,), dielectric=(dielectric,), empty=(p.work / 'empty.csv',), folder=(p.work / 'folder.csv',), link=(link,), mixed=(RAM, table),
                 plain=(plain,), mesh=(p.work / 'box.stl',), mesh_and_ram=(RAM, p.work / 'box.stl'), missing=(p.work / 'gone.csv',))
    for name, paths in cases.items():
        for where, place in dict(block=block, line=line, beside=beside).items():
            files_before, rows, problems = dict(listed.files), window.table.rowCount(), len(p.problems)
            asked.clear()
            dialogs, drag = len(p.dialogs), Drag(*paths)
            taken = drag.move(place)
            shown = pointed_out()
            given = drag.drop()
            pause(.4)
            p.pump(lambda: not page._look.isActive() and not window._background_job_active(), what='what was dropped')
            told = [re.sub(r'\s+', ' ', each)[:110] for each in p.dialogs[dialogs:]] + asked + [each['error'][:110] for each in p.problems[problems:]]
            del p.problems[problems:]
            print(f'     {name:12} on {where:6}: taken {taken}, told the source {str(given).split(".")[-1]}, pointed out {shown}, materials changed {listed.files != files_before}, '
                  f'{window.table.rowCount() - rows} datasets, mesh {Path(page.mesh.path()).name}, {told}', flush=True)
            if name == 'two':
                say(not taken and not shown and listed.files == files_before and window.table.rowCount() == rows and not told, f'two material files on {where}: refused')
            if 'mesh' in name:
                say(taken and Path(page.mesh.path()).name == 'box.stl', f'{name} on {where}: the mesh is entered')
                enter(rocket)
                listed.use(dict(zip(BLOCKS, ['', RAM, FOAM])))
            if name == 'plain':
                say(window.table.rowCount() == rows + 1, f'a dataset on {where} goes to the datasets')
                window.main_tabs.setCurrentWidget(window.po_solver)
                p.pump()

if 'all' in wanted and has_all:
    everyone = listed.choice(None)
    told = []
    listed.changed.connect(lambda: told.append(dict(listed.files)))
    for number in range(40):
        skins = {key: chance.choice(['', RAM, FOAM]) for key in BLOCKS}
        listed.use(skins)
        p.pump()
        used = set(skins.values())
        wish = (METAL if used == {''} else Path(next(iter(used))).name) if len(used) == 1 else ''
        shown = everyone.currentText()
        if shown != wish or (len(used) > 1) != (everyone.currentIndex() == -1 and everyone.placeholderText() == 'Mixed'):
            say(False, f'All blocks shows {shown!r} (placeholder {everyone.placeholderText()!r}, index {everyone.currentIndex()}) for {skins}')
        # choose with the keyboard, as a person does
        told.clear()
        everyone.setFocus()
        row = chance.randrange(everyone.count() - 1)
        target = everyone.itemData(row)
        everyone.showPopup()
        p.pump()
        view = everyone.view()
        view.setCurrentIndex(everyone.model().index(row, everyone.modelColumn(), everyone.rootModelIndex()))
        QTest.keyClick(view, Qt.Key.Key_Return)
        p.pump()
        same = {key: listed.files.get(key) or '' for key in BLOCKS} == dict.fromkeys(BLOCKS, target)
        if not (same and len(told) == 1 and everyone.currentText() == (Path(target).name if target else METAL)):
            say(False, f'All blocks with {target!r} by keyboard: files {listed.files}, told {len(told)} times, shows {everyone.currentText()!r}')
    say(True, '40 random skins: what All blocks shows, and a choice by keyboard in it')
    p.files.append(TILE)
    told.clear()
    everyone.setCurrentIndex(everyone.count() - 1)
    everyone.activated.emit(everyone.currentIndex())
    p.pump()
    say(set(listed.files.values()) == {TILE} and len(told) == 1 and page.output.edit.text().endswith('tile'), f'a file from the window for all blocks; the name is {page.output.edit.text()!r}')
    kept = page.entries()
    page._remember()
    listed.use({})
    page._restore()
    p.pump(lambda: not page._reading() and not page._look.isActive(), what='the mesh')
    say(page.entries()['materials'] == kept['materials'] and listed.choice(None).currentText() == 'tile.csv', 'remembered for the next start')

if 'folders' in wanted:
    asked = []
    QFileDialog.getOpenFileName = staticmethod(lambda parent=None, caption='', where='', kinds='', *rest, **named: (asked.append((caption, str(where))), ('', ''))[1])
    listed._folder = ''
    listed.use({})

    def browse(key):
        choice = listed.choice(key)
        choice.setCurrentIndex(choice.count() - 1)
        choice.activated.emit(choice.currentIndex())
        p.pump()
        return Path(asked[-1][1]) if asked[-1][1] else None

    say(browse(BLOCKS[0]) == rocket.parent, f'the first one beside the mesh: {asked[-1]}')
    Drag_ = Drag(RAM)
    place = listed.choice(BLOCKS[1]).mapTo(window, listed.choice(BLOCKS[1]).rect().center())
    Drag_.move(place)
    Drag_.drop()
    say(browse(BLOCKS[0]) == files, f'after a drop, beside the dropped one: {asked[-1]}')
    say(browse(BLOCKS[1]) == Path(RAM), f'in a line with a file, at this file: {asked[-1]}')
    if has_all:
        say(browse(None) == files and 'all blocks' in asked[-1][0], f'all blocks: {asked[-1]}')

if 'kinds' in wanted:
    from GRIM_Backend.po.calculation import coated_skin
    names = dict(f=['frequency_hz', 'Frequency (GHz)', 'freq_MHz', 'f [kHz]', 'FREQUENCY HZ', 'frequency', 'frequency_mhz', 'freq mHz'],
                 r=['resistance_ohm', 'Resistance (Ohms)', 'RESISTANCE [\u03a9]', 'resistance', 'resistance_ohms'],
                 x=['reactance_ohm', 'Reactance (ohms)', 'reactance [ohm]', 'x_ohm'], other=['eps_real', 'rcs_dbsm', '', '1e9'])
    different, takes = [], 0
    for number in range(2000):
        columns = [chance.choice(names[kind]) for kind in ('f', 'r', 'x')]
        if chance.random() < .3:
            columns[chance.randrange(3)] = chance.choice(names[chance.choice('frx')] + names['other'])
        chance.shuffle(columns)
        if chance.random() < .1:
            columns.append(chance.choice(names['other']))
        lines = [chance.choice(['# FREDDY', '', '   ', '#', '  # note, with, commas']) for _ in range(chance.randrange(4))]
        quote = chance.random() < .2
        head = ','.join(f'"{each}"' if quote else each for each in columns)
        first = [index for index, each in enumerate(columns) if each.lower().startswith('f')]
        row = ['100'] * len(columns)
        text = chance.choice(['\n', '\r\n']).join([*lines, head, ','.join(row), ''])
        file = p.work / f'kind{chance.choice([".csv", ".CSV", ".csv", ".txt"])}'
        file.write_bytes(text.encode(chance.choice(['utf-8', 'utf-8-sig', 'utf-8-sig', 'utf-16'])))
        said = coated_skin.is_material(str(file)) if hasattr(coated_skin, 'is_material') else None
        try:
            coated_skin.skin_impedance(str(file), [100e-9]) if False else __import__('ghost_backend.twod.geometry', fromlist=['x'])._load_impedance_csv(str(file))
            reads = True
        except (ValueError, OSError):
            reads = False
        takes += reads
        if said != reads:
            different.append((columns, file.suffix, said, reads))
        file.unlink()
    say(not different, f'2,000 random files, {takes} of them materials: the same answer as the reader ({len(different)} others: {different[:3]})')

if 'looks' in wanted:
    listed.use(dict(zip(BLOCKS, ['', RAM, FOAM])))
    for theme, (wide, high) in itertools.product(('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'), ((1366, 700), (1550, 900), (1024, 700))):
        window._apply_application_palette(theme, persist=False)
        window.resize(wide, high)
        pause(.25)
        areas = [area for area in page.findChildren(QScrollArea) if area.isAncestorOf(listed)]
        bar = areas[0].verticalScrollBar() if areas else None
        room = (areas[0].widget().height(), areas[0].viewport().height()) if areas else None
        text = ''
        if has_all:
            everyone = listed.choice(None)
            picture_ = everyone.grab().toImage()
            option = QStyleOptionComboBox()
            everyone.initStyleOption(option)
            box = everyone.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, everyone)
            ratio = picture_.devicePixelRatio()
            dots = [QColor(picture_.pixel(x, y)) for x in range(int(box.left() * ratio), int(box.right() * ratio)) for y in range(int(box.top() * ratio), int(box.bottom() * ratio))]

            def light(color):
                parts = [value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4 for value in (color.redF(), color.greenF(), color.blueF())]
                return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

            ground = max(set(each.rgb() for each in dots), key=[each.rgb() for each in dots].count)
            shades = [(max(light(each), light(QColor(ground))) + .05) / (min(light(each), light(QColor(ground))) + .05) for each in dots]
            text = f', "Mixed" stands out {max(shades):.1f} times'
            if max(shades) < 4.5:
                say(False, f'{theme}: "Mixed" is hard to read, contrast {max(shades):.1f}')
        fits = bar is None or bar.maximum() == 0
        say(fits or (wide, high) == (1024, 700), f'{theme}, {window.width()} x {window.height()}: entries {room} px of content and room, scroll bar {not fits}{text}')
        picture(f'{theme.lower().replace(" ", "_")}_{wide}')

if 'solve' in wanted:
    def solved(skins, by_drop):
        listed.use(dict.fromkeys(BLOCKS, ''))
        if by_drop:
            for key, file in skins.items():
                if file:
                    drag = Drag(file)
                    drag.move(listed.choice(key).mapTo(window, listed.choice(key).rect().center()))
                    drag.drop()
        else:
            listed.use(skins)
        for key, text in dict(frequencies_ghz='3', azimuths_deg='0, 30, 90', elevations_deg='0').items():
            page.axes[key].list.setText(text)
            page.axes[key].mode.setCurrentIndex(0)
        p.pump(lambda: not page._look.isActive(), what='the entries')
        count = len(page.runs.runs)
        page.solve_button.click()
        p.pump(lambda: len(page.runs.runs) > count or page.error.isVisible(), what='the run')
        return page.runs.runs[-1] if len(page.runs.runs) > count else None

    strong, weak = str(files / 'strong.csv'), str(files / 'weak.csv')
    Path(strong).write_bytes((example / 'magnetic_100mil.csv').read_bytes())
    Path(weak).write_bytes((example / 'dielectric_100mil.csv').read_bytes())
    skins = dict(zip(BLOCKS, [strong, '', weak]))
    chosen = solved(skins, False)
    p.pump(lambda: not page.job_is_running(), timeout=200, what='the first run')
    dropped = solved(skins, True)
    if dropped is not None:                      # while it goes on, another material is dropped
        drag = Drag(PAINT)
        drag.move(listed.choice(BLOCKS[1]).mapTo(window, listed.choice(BLOCKS[1]).rect().center()))
        say(drag.drop() == COPY and listed.files[BLOCKS[1]] == PAINT, f'a material is dropped while a run is {dropped.state}')
    p.pump(lambda: not page.job_is_running(), timeout=200, what='the second run')
    same = chosen is not None and dropped is not None and all(np.array_equal(chosen.levels[pol], dropped.levels[pol]) for pol in chosen.levels)
    say(same, f'dropped and chosen materials give the same levels: {({pol: np.round(np.ravel(values)[:3], 3).tolist() for pol, values in dropped.levels.items()} if dropped else page.error.text())}')
    say(dropped is not None and PAINT not in str(dropped.entries), 'the run keeps the materials that it was started with')
    picture('solved')

for each in p.problems:
    say(False, f"{each['where']}: {each['error'][:300]}")
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {p.tree.name}, {" ".join(wanted)}, seed {SEED}', flush=True)
leave(bool(wrong))
