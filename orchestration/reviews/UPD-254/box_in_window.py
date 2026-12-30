"""UPD-254 in GRIM's window: "Gap: correct slanted looks", its texts and everything UPD-169/bare_metal.py does with the box under its new name.

    PYTHONPATH=orchestration/checks python box_in_window.py save CHECKOUT FOLDER          vehicles with every setting, written and built by that version
    PYTHONPATH=orchestration/checks python box_in_window.py CHECKOUT OUT FILES [names] [PART of bare_metal.py ...]     KEPT=folder of "save"

names      the texts of the box and its hover text on the page and in the window that adds a line
"""
import sys
from pathlib import Path

saving_254 = sys.argv[1] == 'save'
mine_254 = [] if saving_254 else sys.argv[4:]
if not saving_254:
    sys.argv[4:] = [part for part in mine_254 if part != 'names'] or ['two']
OLD_254 = Path(__file__).resolve().parent.parent / 'UPD-169' / 'bare_metal.py'
text_254 = OLD_254.read_text(encoding='utf-8')
if saving_254:                                              # a vehicle has no name field anymore since UPD-186
    text_254 = text_254.replace("place_169 / 'rocket.stl', name=name_169)", "place_169 / 'rocket.stl')")
    __file__ = str(OLD_254)
    exec(compile(text_254, __file__, 'exec'), globals())
assert text_254.count("line_169['bare_metal']") == 1
text_254 = text_254.replace("line_169['bare_metal']", "line_169['slant']")
text_254 = text_254.replace('panel.load_recipe_button.click()', 'panel.open_vehicle_action.trigger()')      # the File menu of UPD-186
cut_254 = '\nfor part_169 in mine_169:'
assert text_254.count(cut_254) == 1, 'the loop at the end of bare_metal.py'
before_254, loop_254 = text_254.split(cut_254)
__file__ = str(OLD_254)
exec(compile(before_254, __file__, 'exec'), globals())


def names():
    from GRIM_Backend.assembly.part_dialogs import LineDialog
    print('page:  ', repr(box_169.text()), '|', repr(box_169.toolTip()), '| checked:', box_169.isChecked())
    seen = []

    def look_at(dialog):
        seen.append((dialog.slant.text(), dialog.slant.toolTip(), dialog.slant.isChecked(), [b.text() for b in dialog.findChildren(QCheckBox)]))
        return 0
    answer = p.on_dialog.get('LineDialog')
    p.on_dialog['LineDialog'] = look_at
    drop([there_254 / 'seam.grim', there_254 / 'seam.csv'])
    settle()
    p.on_dialog.pop('LineDialog')
    if answer:
        p.on_dialog['LineDialog'] = answer
    print('window:', seen)


if 'names' in mine_254:
    there_254 = tree / 'GRIM_Backend/assembly/example' if 'tree' in globals() else Path(sys.argv[1]) / 'GRIM_Backend/assembly/example'
    names()
exec(compile('for part_169 in mine_169:' + loop_254, __file__, 'exec'), globals())
