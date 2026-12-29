"""results_line.py CHECKOUT OUT FILES: pictures of Assembly's Results after a change, in Dark and Windows Classic; and a line whose outward direction runs along the line itself.

    PYTHONPATH=orchestration/checks python results_line.py CHECKOUT OUT FILES        FILES: the folder with the rocket"""
import os
import sys
from pathlib import Path
HERE_R = Path(__file__).resolve().parents[1]; out_r = Path(sys.argv[2]).resolve(); sys.argv[4:] = ['none']
__file__ = str(HERE_R / 'UPD-186' / 'vehicle_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
place = example_vehicle('looks'); print('    built', build_186()); names = [part.name for part in panel.vehicle_parts() if part.name]
tabs = window.assembly_workspace.viewer_tabs; tabs.setCurrentWidget(window.assembly_workspace.response_comparison); settle()
for theme in ('Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False); settle()
    for changed in (False, True):
        if changed: check_part(names[0], False)
        settle(); p.pump(); out_r.mkdir(parents=True, exist_ok=True); window.grab().save(str(out_r / f'{theme.split()[0]}_{"changed" if changed else "built"}.png'))
        if changed: check_part(names[0], True)
window._apply_application_palette('Dark', persist=False)
before = len(p.problems)
for units in ('meters', 'millimeters', 'inches'):
    choose(panel.coordinate_units, units); settle(); wait_160(); print('    units of the points:', units, '| errors:', [each['error'][:120] for each in p.problems[before:]], '|', told_186()['bar'][:100])
line = place / 'seam.csv'; rows = line.read_text().splitlines(); head = rows[0].split(','); print('    head', head, rows[1])
if 'nx' in head or len(head) > 4: print('    (the file has its own directions)')
from GRIM_Backend.assembly import line_points
import numpy as np, inspect
if hasattr(line_points, 'direction_words'):
    print('    direction_words', inspect.signature(line_points.direction_words))
    for direction in ((0., 0., 1.), (0., 0., 0.), (1., 1., 0.)):
        try: print('   ', direction, repr(line_points.direction_words(np.array(direction))))
        except Exception as error: print('   ', direction, type(error).__name__, error)
panel._recipe_dirty = False; [print('PROBLEM', each['error'][:200]) for each in p.problems[:5]]; from probe_kit import leave as leave_r; leave_r(0)
