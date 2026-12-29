"""The cell at the real mouse in FREDDY's three tables of materials and in the PPT tab's lists: material_tables.py CHECKOUT OUT [alone]

On a Windows runner. These are the views outside Assembly whose rows have two colors. For each, in each theme: the color of a cell in a row that
isn't selected, without the mouse and with it. For the tables also how many points of each cell the mouse changes, in such a row and in the
selected one, and a number for the look without the mouse, to compare two versions. "alone": the tables in FREDDY's own window, without GRIM.
On other systems the mouse is only imitated.
"""
import sys
from pathlib import Path

ALONE = 'alone' in sys.argv
base_189 = Path(__file__).resolve().parent.parent / 'UPD-188/hover_tables.py'
__file__ = str(base_189)
text_189 = base_189.read_text(encoding='utf-8').split('\nvehicle = Vehicle(')[0]
if ALONE:
    # The kit's window is then FREDDY's own one.
    sys.path[:0] = [str(Path(sys.argv[1]).resolve() / 'tools/FREDDY')]
    import probe_kit

    def own_window(self):
        from PySide6.QtWidgets import QApplication
        from ibc.ui import ImpedanceGui
        self.app = QApplication.instance() or QApplication([])
        self.own = ImpedanceGui()
        self.own.resize(1500, 950); self.own.show(); self.app.processEvents()
        return self.own
    probe_kit.Probe.window = own_window
exec(compile(text_189, str(base_189), 'exec'))


def tables(gui, name, short):
    for view, table in ((explorer.frequency_table, 'compare at frequency'), (explorer.summary_table, 'file summary'), (explorer.raw_table, 'raw values')):
        page = next(i for i in range(explorer.detail_tabs.count()) if explorer.detail_tabs.widget(i) in (view, view.parentWidget()))
        explorer.detail_tabs.setCurrentIndex(page); rest(.4)
        all_of(view, f'{name}: {table}', f'{short}_{table.replace(" ", "")}')


def of_a_list(view, name, short):
    """The same for a list, whose rows are single items: the colors at the end of its last row in sight."""
    view.clearSelection(); view.setCurrentRow(0); rest(.2)
    inside = view.viewport().rect()
    row = max(i for i in range(view.count()) if inside.contains(view.visualItemRect(view.item(i)).center()))
    box = view.visualItemRect(view.item(row)).intersected(inside)
    mouse(window.mapToGlobal(QPoint(window.width() // 2, 4)))
    before = seen(view, box)
    mouse(view.viewport().mapToGlobal(box.center()))
    after = seen(view, box)
    old, new = (color(image, box.width() - 6, 4) for image in (before, after))
    changed = sum(before.pixel(x, y) != after.pixel(x, y) for x in range(before.width()) for y in range(before.height()))
    good = 'same ' if not changed else 'right' if contrast(old, new) < 1.6 else 'WRONG'
    print(f'{good}  {name:58s} {old} -> {new}, row {row} of {view.count()}, points that the mouse changes: {changed}', flush=True)
    after.save(str(p.out / f'list_{short}.png'))


if ALONE:
    gui = window
else:
    names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]
    tab = lambda name: (window.main_tabs.setCurrentIndex(next(i for i, text in enumerate(names) if text.startswith(name))), rest(.6))
    window._handle_files_dropped([str(example / name) for name in ('rocket.grim', 'fastener.grim', 'seam.grim')])
    p.pump(lambda: window.table.rowCount() >= 3, 60, 'the datasets')
    tab('FREDDY')
    gui = window.freddy_integration.workspace
explorer = gui.material_explorer
gui._select_mode(gui._mode_labels.index('Material Explorer'))
materials = sorted((p.tree / 'tools/FREDDY/materials').glob('*.csv'))[:4]
explorer.add_requests([(str(path), path.stem) for path in materials]); rest(1)
explorer.compare_frequency_edit.setText('3'); explorer.compare_button.click(); rest(.5)
print('materials', len(materials), 'rows', [view.model().rowCount() for view in (explorer.frequency_table, explorer.summary_table, explorer.raw_table)], flush=True)
if ALONE:
    for dark in (True, False):
        gui.dark_mode_var.set(dark); rest(.6)
        tables(gui, f'FREDDY alone, {"dark" if dark else "light"}', f'alone_{"dark" if dark else "light"}')
else:
    ppt = window.ppt_workspace
    for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
        window._apply_application_palette(theme, persist=False); rest(.6)
        tab('FREDDY')
        tables(gui, theme, theme.replace(' ', ''))
        tab('PPT')
        for view in (ppt.dataset_list, ppt.frequency_list):
            shown(view)
            if view.count() < 2 or view.viewport().visibleRegion().isEmpty():
                print(f'WRONG  {theme}: {view.objectName()} has {view.count()} rows, or is not in sight', flush=True); continue
            of_a_list(view, f'{theme}: PPT, {view.objectName()}', f'{theme.replace(" ", "")}_{view.objectName()}')
    window._confirm_python_script_close = lambda *_: True
print('problems', p.problems)
leave(1 if p.problems else 0)
