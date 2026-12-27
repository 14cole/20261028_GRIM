"""UPD-123: the whole way with a rocket in the window, from rocket_files.py's files: an inlet that stays in place, four latches from a CSV,
a joint; pictures of every step, and the field against the sum that the backend's own pieces give.

    PYTHONPATH=orchestration/checks python rocket_window.py CHECKOUT OUT FILES [WIDTH HEIGHT]
"""
import shutil
import sys
from pathlib import Path

files, size = Path(sys.argv[3]).resolve(), [int(a) for a in sys.argv[4:6]] or [1280, 720]
probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
for each in files.iterdir():
    if each.is_file():
        shutil.copy(each, p.work / each.name)


def shot(widget, name):
    p.pump()
    widget.grab().save(str(p.out / f'{name}_{size[0]}.png'))


def cut(widget):
    """Texts that their widget can't show whole."""
    from PySide6.QtWidgets import QAbstractButton, QLabel
    found = []
    for each in [*widget.findChildren(QLabel), *widget.findChildren(QAbstractButton)]:
        if not each.isVisible() or not each.text() or isinstance(each, QLabel) and each.wordWrap():
            continue
        wanted = each.sizeHint().width()
        if wanted > each.width() + 1 or each.visibleRegion().boundingRect().width() + 1 < min(each.width(), wanted):
            found.append((type(each).__name__, each.text()[:60], each.width(), wanted))
    return found


def ask(kind, dialog_name, shot_name, response, csv=None, name=None, without=None):
    def answer(dialog):
        shot(dialog, f'{shot_name}_empty')
        dialog.pickers['response'].set_path(str(p.work / response)); dialog.pickers['response'].editing_finished.emit()
        if csv:
            dialog.csv.set_path(str(p.work / csv)); dialog.csv.editing_finished.emit()
        if name and hasattr(dialog, 'name_edit'):
            dialog.name_edit.setText(name)
        shot(dialog, shot_name)
        print(f'{shot_name}: check "{dialog.check.text()}", problem "{dialog.problem.text()}", size {dialog.size().toTuple()}, cut {cut(dialog)}')
        dialog.accept()
        if not dialog.result():
            print('   not added:', dialog.problem.text())
            shot(dialog, f'{shot_name}_refused')
        return dialog.result()

    p.on_dialog[dialog_name] = answer
    panel.add_part_actions[kind].trigger()
    settle()
    print('   status:', panel.status_label.text(), '| next:', panel.next_step_label.text())


window.resize(*size)
with p.step('the rocket'):
    shot(window, '1_empty')
    menu = [(key, action.text(), action.toolTip()) for key, action in panel.add_part_actions.items()]
    print('menu:', menu)
    panel.clear_all(); settle()
    browse(panel.base_picker, 'rocket.grim')
    if not panel.surface_picker.path():
        browse(panel.surface_picker, 'rocket.stl')
    print('mesh', panel.surface_picker.path().rsplit('/', 1)[-1], 'units', panel.surface_units.currentData(), panel.coordinate_units.currentData())
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    shot(window, '2_body')
    ask('piece', 'SolidDialog', '3_inlet', 'inlet.grim')
    ask('piece', 'SolidDialog', '4_latches', 'latch.grim', 'latches.csv')
    ask('line', 'LineDialog', '5_joint', 'joint.grim', 'joint.csv')
    print('parts:', [(part.kind, part.name, part.label, part.placed, part.response, part.problem) for part in panel.vehicle_parts()])
    for part in panel.vehicle_parts():
        panel.show_part(part.kind, part.name) if part.name else panel.show_part(part.kind)
        settle()
        shot(window, f'6_page_{part.kind}')
        print(f'   page of {part.label}: cut', cut(window))
    browse(panel.output_picker, 'built.grim')
    panel.preview_button.click(); settle()
    print('advice:', advice().strip()[:900])
    total = build('built.grim')
    print('built', total.shape)
    np.savez(p.out / 'built.npz', total=total)
    shutil.copy(p.work / 'built.grim', p.out / 'built.grim')
    shot(window, '7_built')

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print('dialogs:', [str(each)[:300] for each in p.dialogs[-6:]])
sys.stdout.flush()
from probe_kit import leave
leave(0)
