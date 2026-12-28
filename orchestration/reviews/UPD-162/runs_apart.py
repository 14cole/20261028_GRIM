"""UPD-161 and UPD-162 in the PO Solver tab: does the list tell each run apart, and is what it says right?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-162/runs_apart.py [twins] [skins] [looks] [columns] [long] [many]      SEED=…  COUNT=…  PICTURES=folder

twins    two coatings with the same name from two folders
skins    COUNT random choices of coatings on a mesh of six blocks, on a coated part and on a whole body: the proposed name, the text in the list,
         the text under the pointer, and both again once the file is opened in an empty list and once "Use these settings" is pressed
looks    COUNT random frequencies, azimuths and elevations: what the list says about them
columns  at every width of the list, with short and long texts: nothing lies outside, the state is whole, no column is gone
long     names that are too long for a file: long names of blocks and of coatings together
many     more runs than the list can show: the new one is in view, whole
"""
import faulthandler
import os
import random
import re
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 240)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QMessageBox, QSplitter
from by_hand import coat, coat_part, enter, looks
from hand import browse, column, mark, open_results, pause, read
from window import RcsGrid, app, open_window, settle, work
from tests.test_assembly_features import box, write_stl
from tests.test_assembly_surface_files import write_exodus

told, wrong = [], 0
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: (told.append(str(a[2]) if len(a) > 2 else ''), QMessageBox.StandardButton.Yes)[1]))
sys.excepthook = lambda kind, value, trace: print('WRONG', ''.join(traceback.format_exception(kind, value, trace)[-4:]), flush=True)
chance = random.Random(int(os.environ.get('SEED', '1')))
SHOTS = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def picture(name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        window.grab().save(str(SHOTS / f'{name}.png'))


LONG = 'a_very_long_name_of_a_coating_as_FREDDY_writes_it_for_a_stack_of_five_layers_on_metal'
BLOCKS = ['nose', 'body', 'wing/left: 1*', 'leading edges of the main wing,', 'tail', 'base']
POINTS = np.array([(x * 1., y * 3., z * .5) for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))])
SIDES = ((4, 3, 2, 1), (5, 6, 7, 8), (1, 2, 6, 5), (2, 3, 7, 6), (3, 4, 8, 7), (4, 1, 5, 8))


def exodus(path, names):
    write_exodus(path, POINTS, [(number, 'SHELL4', np.array([side]) - 1) for number, side in enumerate(SIDES, 1)], names=names)


TABLE = 'frequency_hz,resistance_ohm,reactance_ohm\n1e8,100,140\n40e9,140,160\n'
for name in ('ram', 'foam', 'paint 2.1', LONG, LONG + '_2'):
    (work / f'{name}.csv').write_text(TABLE)
(work / 'other').mkdir()
(work / 'other/ram.csv').write_text(TABLE.replace('140', '150'))
exodus(work / 'blocks.exo', BLOCKS)
write_stl(work / 'box.stl', box((1., 3., .5)))
write_stl(work / 'front.stl', box((1., 3., .5))[np.isclose(box((1., 3., .5))[..., 1].min(axis=1), 1.5)])
window = open_window(1550, 900)
settle(window, .3)
window.main_tabs.setCurrentWidget(window.po_solver)
settle(window, .3)
page = window.po_solver.workspace
NEW = page.runs.table.columnCount() > 4
print('the list has the columns', [page.runs.table.horizontalHeaderItem(at).text() for at in range(page.runs.table.columnCount())])


def error():
    return page.error.text() if page.error.isVisible() else ''


def solve(wait=60):
    """Press Solve; the run, or None if it was refused."""
    before = len(page.runs.runs)
    page.solve_button.click()
    pause(5, lambda: len(page.runs.runs) > before or error())
    if len(page.runs.runs) == before:
        return None
    run = page.runs.runs[-1]
    if wait:
        pause(wait, lambda: not page.job_is_running())
    return run


def cell(run, title):
    return page.runs.table.item(page.runs.runs.index(run), column(page, title)).text()


def plain(html):
    return [re.sub(r'<[^>]+>', '', each) for each in re.findall(r'<p>(.*?)</p>', html, re.S)]


def clear():
    while page.runs.runs:
        page.runs.select(page.runs.runs[0]); page.runs.remove_button.click(); app.processEvents()
    page.output.edit.setText(''); page.output.edit.textEdited.emit('')          # a name that was typed is gone, and one is proposed again


# ---- my own words for a skin and for looks, from what the submission says ------------

def groups(skin):
    """[(blocks, coating)] in the order in which the coatings come up."""
    order = []
    for block, file in skin.items():
        if file and file not in order:
            order.append(file)
    return [([block for block, each in skin.items() if each == file], file) for file in order]


def words(skin):
    found = groups(skin)
    if not found:
        return 'Metal'
    if len(found) == 1 and len(found[0][0]) == len(skin):
        return Path(found[0][1]).stem
    return '; '.join(', '.join(blocks) + ': ' + Path(file).stem for blocks, file in found)


def file_name(mesh, skin):
    found = groups(skin)
    parts = [Path(mesh).stem, 'po']
    if len(found) > 2:
        return '_'.join(parts + [f'{len(found)}_coatings'])
    for blocks, file in found:
        if not (len(found) == 1 and len(blocks) == len(skin)):
            parts += [''.join('_' if letter in '<>:"|?*\\/' else letter for letter in block)[:32] for block in blocks] if len(blocks) < 3 else [f'{len(blocks)}_blocks']
        parts.append(Path(file).stem)
    return '_'.join(parts)


def number(value):
    return f'{value:.6g}'


def look_words(frequencies, azimuths, elevations):
    span = lambda values, unit: (number(min(values)) + (f' to {number(max(values))}' if max(values) > min(values) else '')) + unit
    turn = sorted(set(round(value % 360., 6) for value in azimuths))
    gaps = [b - a for a, b in zip(turn, turn[1:] + [turn[0] + 360.])]
    even = sorted(azimuths)
    step = max((b - a for a, b in zip(even, even[1:])), default=999.)
    full = step <= 45. and max(gaps) <= step + 1e-6
    return ', '.join([span(frequencies, ' GHz'), 'el ' + span(elevations, '°')] + ([] if full else ['az ' + span(azimuths, '°')]))


# ---- the parts ------------------------------------------------------------------------

def skins(count):
    looks(page, '3', '0:350:10', '0')
    kept = []
    for turn in range(count):
        kind = chance.choice(['blocks'] * 5 + ['part', 'whole'])
        if kind == 'blocks':
            if Path(page.mesh.path() or 'x').name != 'blocks.exo':
                browse(page, work / 'blocks.exo'); pause(5, lambda: len(page.materials.lines()) == 6)
            files = [''] * 6
            for line in range(6):
                files[line] = chance.choice(['', '', '', 'ram', 'foam', 'paint 2.1'] if turn % 3 else ['ram'])
            if turn % 7 == 3:
                files = ['ram'] * chance.randint(1, 6) + [''] * 6
            skin = {}
            for line, block in enumerate(BLOCKS):
                file = str(work / f'{files[line]}.csv') if files[line] else ''
                coat(page, file, line)
                skin[block] = file
            mesh = 'blocks.exo'
        else:
            if Path(page.mesh.path() or 'x').name != 'box.stl':
                browse(page, work / 'box.stl'); pause(5, lambda: len(page.materials.lines()) < 6)
            file = str(work / f"{chance.choice(['ram', 'foam', 'paint 2.1'])}.csv")
            if kind == 'part':
                if not page.area:
                    coat_part(page, work / 'front.stl')
                coat(page, file)
                skin = {'front': file, '': ''}
            else:
                if page.area:
                    page.whole_button.click(); read(page)
                coat(page, file if turn % 2 else '')
                skin = {'': file if turn % 2 else ''}
            mesh = 'box.stl'
        read(page)
        proposed = Path(page.output.path()).name.removesuffix('.grim')
        want = file_name(mesh, skin)
        if not re.fullmatch(re.escape(want) + r'(_\d+)?', proposed):
            say(False, f'the proposed name is {proposed!r} for {words(skin)!r}; expected {want!r}')
        run = solve()
        if run is None or run.state != 'Done':
            say(False, f'{words(skin)!r}: not solved: {error() or (run and run.said)}')
            continue
        tip = plain(run.tip())
        if cell(run, 'Material') != words(skin) or Path(run.path).name != proposed + '.grim' or not Path(run.path).is_file():
            say(False, f"the list says {cell(run, 'Material')!r} for {words(skin)!r}; saved as {Path(run.path).name}")
        kept.append((run, skin, proposed, tip, cell(run, 'Material'), cell(run, 'Looks') if NEW else ''))
    names = [each[2] for each in kept]
    say(len(kept) == count and len(set(names)) == count, f'{count} choices of coatings: names, texts and files as said, for example {names[:4]}; texts {sorted({each[4] for each in kept}, key=len)[-3:]}')
    # opened again from their files
    paths = [each[0].path for each in kept]
    clear()
    open_results(page, *paths); pause(10, lambda: len(page.runs.runs) == len(kept))
    differs = []
    for run in page.runs.runs:
        old = next(each for each in kept if each[0].path == run.path)
        now = (plain(run.tip()), cell(run, 'Material'), cell(run, 'Looks') if NEW else '')
        if now != (old[3], old[4], old[5]):
            differs.append((Path(run.path).name, now, old[3:]))
    say(len(page.runs.runs) == len(kept) and not differs, f'opened again from their files: the same texts {differs[:1]}')
    # and with their settings entered again
    bad = []
    for run in list(page.runs.runs):
        old = next(each for each in kept if each[0].path == run.path)
        mark(page, run); page.runs.use_button.click(); read(page); pause(1, lambda: False) if False else None
        proposed = Path(page.output.path()).name.removesuffix('.grim')
        want = file_name(page.mesh.path(), old[1])
        if not re.fullmatch(re.escape(want) + r'_\d+', proposed):
            bad.append((old[2], proposed))
    say(not bad, f'"Use these settings" proposes the name of that run with the next number: {bad[:3]}')
    # a name that was typed stays
    run = page.runs.runs[0]
    mark(page, run); page.runs.use_button.click(); read(page)
    page.output.edit.setText('my name'); page.output.edit.textEdited.emit('my name'); page.output.edit.editingFinished.emit()
    mine = solve()
    mark(page, mine); page.runs.use_button.click(); read(page)
    after = Path(page.output.path()).name
    say(Path(mine.path).name == 'my name.grim' and after.startswith('my name'), f'a name of the user: {Path(mine.path).name}, and with its settings again {after}')
    picture('skins')


def looks_(count):
    clear()
    browse(page, work / 'box.stl'); read(page)
    if page.area:
        page.whole_button.click(); read(page)
    coat(page, '')
    bad, seen = [], []
    for turn in range(count):
        texts, values = [], []
        for key in ('frequency', 'azimuth', 'elevation'):
            if key == 'azimuth' and chance.random() < .6:
                texts.append(chance.choice(['0:360:10', '0:350:10', '-180:180:15', '0:357:7', '0:180:10', '-90:90:15', '0:315:45', '0:300:60', '45:404:10', '0:340:10', '0:360:60']))
            elif key == 'azimuth':
                texts.append(chance.choice(['0', '90', '0, 90, 180, 270', '0, 45, 90, 135, 180, 225, 270, 315', '10, 20', '0, 180', '350, 10', '-12.5, 12.5']))
            elif key == 'frequency':
                texts.append(chance.choice(['3', '2, 4', '1:3:.5', '9.375', '10.123456', '2, 1', '0.3']))
            else:
                texts.append(chance.choice(['0', '0, 30', '-10:10:5', '-5', '89.5', '30, 0, 15', '-0.25, 0.25']))
            if ':' in texts[-1]:
                start, stop, step = (float(part) for part in texts[-1].split(':'))
                values.append([start + step * at for at in range(int((stop - start) / step + 1e-9) + 1)])
                if key == 'azimuth' and values[-1][-1] - values[-1][0] == 360:
                    values[-1].pop()                        # the same look as the first one, so it is solved once
            else:
                values.append([float(part) for part in texts[-1].split(',')])
        looks(page, *texts)
        read(page)
        run = solve()
        if run is None or run.state != 'Done':
            say(False, f'{texts}: not solved: {error() or (run and run.said)}'); continue
        grid = RcsGrid.load(run.path)                   # what the file really holds
        solved = [sorted(set(float(each) for each in axis)) for axis in (grid.frequencies, grid.azimuths, grid.elevations)]
        for want in (look_words(*values), look_words(*solved)):
            if cell(run, 'Looks') != want:
                bad.append((texts, cell(run, 'Looks'), want))
        tip = plain(run.tip())[-1]
        want = ', '.join(f'{name} {number(axis[0])}' + (f' to {number(axis[-1])}' if len(axis) > 1 else '') + f'{unit} ({len(axis)})'
                         for name, unit, axis in zip(('Frequency', 'azimuth', 'elevation'), (' GHz', '°', '°'), solved))
        if tip != want:
            bad.append((texts, tip, want))
        seen.append(cell(run, 'Looks'))
        clear()
    say(not bad, f'{count} random looks: {bad[:3]}')
    print('      such as', sorted(set(seen), key=len)[-3:], sorted(set(seen), key=len)[:2])


def upper_splitter():
    up = page.runs.parentWidget()
    while up is not None and not isinstance(up, QSplitter):
        up = up.parentWidget()
    return up


def columns():
    clear()
    browse(page, work / 'blocks.exo'); pause(5, lambda: len(page.materials.lines()) == 6)
    looks(page, '3', '0:350:10', '0')
    for skin, look in (([''] * 6, ('3', '0:350:10', '0')), (['ram'] + [''] * 5, ('1:3:1', '0:180:10', '0, 30')), ([LONG, 'ram', 'foam', '', '', ''], ('2', '0:350:10', '-10:10:5')),
                       ([LONG] * 6, ('2, 3', '0', '0'))):
        for line, name in enumerate(skin):
            coat(page, str(work / f'{name}.csv') if name else '', line)
        looks(page, *look); read(page); solve()
    # one that fails and one that waits
    split, table = upper_splitter(), page.runs.table
    header, bad, seen = table.horizontalHeader(), [], {}
    if split is None or split.orientation().name != 'Horizontal':
        print('      the list stands below the entries: its width is not looked at')
        return
    whole = sum(split.sizes())
    for size in [(1550, 900), (1366, 700), (1100, 640), (1920, 1010)]:
        window.resize(*size); settle(window, .1)
        whole = sum(split.sizes())
        for share in range(5, 100, 5):
            split.setSizes([whole * (100 - share) // 100, whole * share // 100]); app.processEvents(); app.processEvents()
            room, widths = table.viewport().width(), [table.columnWidth(at) for at in range(table.columnCount())]
            state = widths[-1]
            need = max(table.sizeHintForColumn(table.columnCount() - 1), header.sectionSizeHint(table.columnCount() - 1))
            seen[page.runs.width()] = widths
            if NEW and (abs(sum(widths) - room) > 1 or table.horizontalScrollBar().maximum() > 0):
                bad.append((size, share, 'the columns take', sum(widths), 'of', room))
            if NEW and (state < need or min(widths) < 12):
                bad.append((size, share, 'widths', widths, 'the state needs', need))
    for width in list(sorted(seen))[:: max(1, len(seen) // 6)]:
        print(f'      list {width} px wide: columns {seen[width]}')
    say(not bad, f'{len(seen)} widths of the list from {min(seen)} to {max(seen)} px: {bad[:3]}')
    window.resize(1550, 900); settle(window, .2); split.setSizes([1000, 1200]); settle(window, .1)
    picture('columns')


def long_():
    """Two coatings with long names, each on two blocks with long names: is the proposed name one that a file can have?"""
    clear()
    names = [f'{letter}_part_of_the_skin_with_a_name'[:32] for letter in 'abcdef']
    exodus(work / 'long names of blocks in a mesh with a long name.exo', names)
    browse(page, work / 'long names of blocks in a mesh with a long name.exo'); pause(5, lambda: len(page.materials.lines()) == 6)
    looks(page, '3', '0:350:10', '0')
    for line, name in enumerate([LONG, LONG, LONG + '_2', LONG + '_2', '', '']):
        coat(page, str(work / f'{name}.csv') if name else '', line)
    read(page)
    proposed = Path(page.output.path()).name
    print(f'      the proposed name has {len(proposed)} letters: {proposed}')
    began = time.monotonic()
    run = solve()
    say(run is not None and run.state == 'Done' and Path(run.path).is_file(), f'a proposed name can be saved: {run and run.state} {(run and run.said) or error()!r}')
    picture('long')
    looks(page, '3', '0:350:10', '0')
    for line, name in enumerate([LONG, '', '', '', '', '']):
        coat(page, str(work / f'{name}.csv') if name else '', line)
    read(page)
    run = solve()
    say(run is not None and run.state == 'Done', f'one long coating on one block: {len(Path(page.output.path()).name)} letters, {run and run.state} {error()!r}')


def many():
    clear()
    browse(page, work / 'box.stl'); pause(5, lambda: len(page.materials.lines()) < 6); read(page); coat(page, '')      # after other blocks, GRIM asks to check the materials
    window.resize(1366, 700); settle(window, .2)
    table, bad = page.runs.table, []
    for at in range(14):
        looks(page, '3', '0:350:10', str(at)); read(page)
        run = solve()
        settle(window, .05)
        if run is None:
            say(False, f'run {at + 1}: refused: {error()!r}, the name is {page.output.edit.text()!r}')
            return
        row = page.runs.runs.index(run)
        spot = table.visualItemRect(table.item(row, 1))
        if not table.viewport().rect().contains(QRect(0, spot.top(), 5, spot.height())):
            bad.append((at + 1, spot.top(), spot.bottom(), table.viewport().height()))
        if page.runs.current() is not run:
            bad.append((at + 1, 'is not the marked one'))
    say(not bad, f'14 runs at 1366 x 700, {table.viewport().height() // table.rowHeight(0)} fit: each new one is in view and marked {bad[:3]}')
    picture('many')
    for _ in range(14):
        page.runs.remove_button.click(); app.processEvents()
    say(not page.runs.runs and (not page.runs.isVisible() or not NEW), f'all removed: {len(page.runs.runs)} runs, the list is {"" if page.runs.isVisible() else "not "}shown')
    window.resize(1550, 900); settle(window, .2)


def twins():
    """Two coatings with the same name from two folders, each on a part of the body."""
    clear()
    browse(page, work / 'blocks.exo'); pause(5, lambda: len(page.materials.lines()) == 6)
    looks(page, '3', '0:350:10', '0')
    for line, name in enumerate(['ram', 'other/ram', 'ram', 'other/ram', 'ram', 'other/ram']):
        coat(page, str(work / f'{name}.csv'), line)
    read(page)
    run = solve(0)
    before = cell(run, 'Material')
    pause(30, lambda: not page.job_is_running())
    print(f'      two files ram.csv: while it goes on {before!r}, done {cell(run, "Material")!r}; under the pointer {plain(run.tip())[-2]!r}')
    say(before == cell(run, 'Material') and cell(run, 'Material') != 'ram', 'two different coatings with one name are not told as one')


ALL = dict(twins=twins, skins=lambda: skins(int(os.environ.get('COUNT', '24'))), looks=lambda: looks_(int(os.environ.get('COUNT', '40'))), columns=columns, long=long_, many=many)
for part in sys.argv[1:] or list(ALL):
    began = time.perf_counter()
    try:
        ALL[part]()
    except Exception:
        wrong += 1
        print('WRONG', part, traceback.format_exc()[-1800:], flush=True)
    print(f'--- {part}: {time.perf_counter() - began:.0f} s', flush=True)
if told:
    print('      questions and messages:', len(told), set(told))
print(f'=== {wrong} WRONG', flush=True)
sys.stdout.flush()
os._exit(bool(wrong))
