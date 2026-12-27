"""UPD-143: the Assembly tab without the window "Combine datasets", beside a version that still has it.

    PYTHONPATH=orchestration/checks python without_window.py CHECKOUT OUT FILES PICTURES

FILES is a folder that UPD-123/rocket_files.py has written. PICTURES gets dots.npz: the 3-D view of the rocket in many states, and the
fields that were built. Compare those of two versions with UPD-131/compare_dots.py. The lines that begin with "text" can be compared, too.
"""
import re
import sys
from pathlib import Path

HERE_143 = Path(__file__).resolve().parent
__file__ = str(HERE_143.parent / 'UPD-142' / 'eyes.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
from PySide6.QtWidgets import QAbstractButton, QCheckBox, QComboBox, QLabel

dots = {}


def told(name, what):
    print('text', name, p._mask(str(what)), flush=True)


def everything_said(where):
    """All words of the tab that can be seen."""
    words = []
    for kind in (QLabel, QAbstractButton, QComboBox, QCheckBox):
        for each in space.findChildren(kind):
            if each.isVisible():
                text = each.currentText() if isinstance(each, QComboBox) else each.text()
                words.append(f'{text}{"" if each.isEnabled() else " (off)"} [{each.toolTip()}]')
    told(where, sorted(set(words)))


with p.step('views'):
    vehicle(lifted=True)
    everything_said('the tab with a vehicle')
    told('list', [[table.item(row, column).text() if table.item(row, column) else None for column in range(5)] for row in range(table.rowCount())])
    presets = [space.cmb_camera_preset.itemText(index) for index in range(space.cmb_camera_preset.count())]
    for theme in 'Dark', 'Windows Classic':
        window._apply_application_palette(theme, persist=False)
        for preset in presets:
            space.cmb_camera_preset.setCurrentText(preset)
            for frames in False, True:
                space.chk_orientation_frames.setChecked(frames)
                for hidden, chosen in ((), 'latch'), (('body',), 'seam'), (('latch', 'seam'), 'joint'), (('body', 'latch', 'lifted', 'bolts', 'joint', 'seam'), 'body'):
                    panel.show_part(*named(chosen))
                    for name in hidden:
                        click_eye(named(name))
                    settle()
                    dots[f'{theme}, {preset}{", arrows" if frames else ""}, {chosen} chosen, without {" ".join(hidden) or "nothing"}'] = picture()
                    for name in hidden:
                        click_eye(named(name))
    window._apply_application_palette('Dark', persist=False)
    space.chk_orientation_frames.setChecked(False)
    space.cmb_camera_preset.setCurrentText('Isometric')

with p.step('drawn again'):                         # Every way that draws the vehicle anew, with something hidden.
    click_eye(named('latch'))
    for name, change in (('units', lambda: (choose(panel.coordinate_units, 'meters'), choose(panel.coordinate_units, 'inches'))), ('use', lambda: (use(named('joint'), False), use(named('joint'), True))),
                         ('mirror', lambda: panel.show_part(*named('seam')) or [getattr(panel.vehicle_feature_controls['line']['mirror'], 'box', panel.vehicle_feature_controls['line']['mirror']).setChecked(on) for on in (True, False)]),
                         ('no body', lambda: (browse(panel.surface_picker, 'rocket.stl'), choose(panel.surface_units, 'inches')))):
        change()
        settle()
        space.cmb_camera_preset.setCurrentText('Isometric')
        canvas.fit_visible()
        dots[f'drawn again: {name}'] = picture()
        told(f'after {name}', (eyes(), space.lbl_status.text(), panel.next_step_label.text()))

with p.step('build'):
    vehicle()                                       # A part that floats beside the body stops the build.
    dots['field'] = np.stack([(field := build('built.grim')).real, field.imag, 0 * field.real], axis=-1).reshape(-1, 3)
    everything_said('after a build')

with p.step('files that GRIM does not know'):
    (p.work / 'old.asy').write_text('{"version": 5, "tree": []}')
    before = window.table.rowCount()
    window._handle_files_dropped([str(p.work / 'old.asy')])
    settle()
    told('an .asy file on the datasets', (window.table.rowCount() - before, window.status.currentMessage()))

with p.step('closing'):
    told('tab titles', [window.main_tabs.tabText(index) for index in range(window.main_tabs.count())])
    panel._recipe_dirty = False
    window._confirm_python_script_close = lambda *_: True
    asked = len(p.dialogs)
    say(window.close(), f'GRIM closes; asked: {p.dialogs[asked:]}')

np.savez_compressed(str(pictures / 'dots.npz'), **dots)
print(len(dots), 'pictures', flush=True)
for problem in p.problems:
    say(False, f"{problem['where']}: {problem['error']}\n{problem.get('trace', '')}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
leave(0)
