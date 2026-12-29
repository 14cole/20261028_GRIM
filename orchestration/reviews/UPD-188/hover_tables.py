"""The lists whose rows have two colors, at the real mouse on a Windows runner: hover_tables.py CHECKOUT OUT

Assembly's parts list and its two lists of placements, and FREDDY's two tables of materials, in each theme: the color of a cell in a row that
isn't selected, without the mouse and with it; how many points of each cell the mouse changes, in such a row and in the selected one; and a
number for the look of the list without the mouse, to compare two versions. On other systems the mouse is only imitated.
"""
import sys
import zlib
from pathlib import Path

base = Path(__file__).resolve().parent.parent / 'PC_cc7573ce/hover_cells.py'
exec(compile(base.read_text(encoding='utf-8').split('\nfrom GRIM_Backend.assembly.headless import Vehicle')[0], str(base), 'exec'))
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.assembly.vehicle_ui import REVIEW
from PySide6.QtWidgets import QScrollArea


def shown(view):
    """Bring it into sight."""
    up = view.parentWidget()
    while up is not None:
        if isinstance(up, QScrollArea):
            up.ensureWidgetVisible(view, 0, 40)
        up = up.parentWidget()
    rest(.5)


def look_of(view):
    """The whole list without the mouse, as one number."""
    mouse(window.mapToGlobal(QPoint(window.width() // 2, 4)))
    image = view.viewport().grab().toImage()
    return f'{zlib.crc32(bytes(image.constBits())):08x} {image.width()}x{image.height()}'


def cells(view, row):
    """How many points of each cell in this row the mouse changes."""
    model, found = view.model(), []
    for column in range(min(model.columnCount(), 6)):
        box = view.visualRect(model.index(row, column)).intersected(view.viewport().rect())
        if box.width() < 4 or box.height() < 4:
            found.append('-'); continue
        mouse(window.mapToGlobal(QPoint(window.width() // 2, 4)))
        before = seen(view, box)
        mouse(view.viewport().mapToGlobal(box.center()))
        after = seen(view, box)
        found.append(sum(before.pixel(x, y) != after.pixel(x, y) for x in range(before.width()) for y in range(before.height())))
    return found


def all_of(view, name, short):
    shown(view); view.scrollToBottom(); rest(.2)
    if not view.isVisible() or view.viewport().visibleRegion().isEmpty():
        print(f'WRONG  {name}: not in sight', flush=True)
        return
    look(view, name, short)
    model = view.model()
    last = max(row for row in range(model.rowCount()) if view.viewport().rect().contains(view.visualRect(model.index(row, 0)).center()))
    keep = view.selectionModel().selection()
    view.selectionModel().clearSelection(); rest(.2)
    plain = look_of(view), cells(view, last)
    view.selectRow(last); rest(.4)
    marked = look_of(view), cells(view, last)
    print(f'       look {plain[0]}, selected {marked[0]}; points at the mouse, by cell: {plain[1]}, in the selected row {marked[1]}', flush=True)
    view.selectionModel().clearSelection()


vehicle = Vehicle(example / 'rocket.grim', example / 'rocket.stl', units='inches')
vehicle.add_3d_part(example / 'fastener.grim', example / 'fastener.csv', folder='Fasteners')
vehicle.add_line(example / 'seam.grim', example / 'seam.csv')
path = vehicle.save(p.work / 'rocket.assembly.json')
names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]


def tab(name):
    window.main_tabs.setCurrentIndex(next(i for i, text in enumerate(names) if text.startswith(name))); rest(.6)


tab('Assembly')
panel = window.feature_assembly_panel
panel.load_recipe_path(str(path))
p.pump(lambda: panel.parts_table.rowCount() >= 4 and not panel.job_is_running(), 90, 'the vehicle')
panel.preview_button.click()
p.pump(lambda: panel.validation_qa_table.rowCount() > 5 and not panel.job_is_running(), 90, 'the placements')
# The list of those that no look sees is filled by hand: the example's looks see every point.
panel.problem_table.show_rows([('point', f'bolt {number}', 'Fastener', '0 in', 'outward', 'Not seen from any angle') for number in range(1, 5)])
tab('FREDDY')
gui = window.freddy_integration.workspace
explorer = gui.material_explorer
gui.mode_stack.setCurrentWidget(explorer)
materials = sorted((p.tree / 'tools/FREDDY').rglob('*.csv'), key=lambda path: path.stat().st_size)[-2:]
explorer.add_requests([(str(path), path.stem) for path in materials]); rest(1)
print('placements', panel.validation_qa_table.rowCount(), 'to look at', panel.problem_table.rowCount(), '| materials', len(materials),
      explorer.summary_table.model().rowCount(), explorer.raw_table.model().rowCount(), flush=True)
for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False); rest(.6)
    short = theme.replace(' ', '')
    tab('Assembly')
    panel.show_part('body')
    all_of(panel.parts_table, f'{theme}: parts list', f'{short}_parts')
    panel.show_part(*REVIEW)
    panel.advanced_section.header.setChecked(True); panel.checks_section.header.setChecked(True); rest(.4)
    all_of(panel.problem_table, f'{theme}: placements to look at', f'{short}_problems')
    all_of(panel.validation_qa_table, f'{theme}: every placement', f'{short}_every')
    tab('FREDDY')
    for view, name in ((explorer.summary_table, 'file summary'), (explorer.raw_table, 'raw values')):
        explorer.detail_tabs.setCurrentWidget(view); rest(.4)
        all_of(view, f'{theme}: FREDDY, {name}', f'{short}_{name.replace(" ", "")}')
window._confirm_python_script_close = lambda *_: True
print('problems', p.problems)
leave(1 if p.problems else 0)
