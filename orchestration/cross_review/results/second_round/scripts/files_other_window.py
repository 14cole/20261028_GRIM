"""Open A, Save as B. Then A is changed in another GRIM window (its fasteners get other places). Build B: whose points does it have?"""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
import csv
def short(v): return str(v).replace(str(D), 'D')
def back(): QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate)); settle()
def rows(path): return [r for r in csv.reader(open(path))]

place = vehicle('ex')
build()
good = rcs(place / 'rocket_vehicle.grim')
menu(panel.new_vehicle_action)
panel._load_recipe_file(str(place / 'rocket_vehicle.assembly.json')); settle()
menu(panel.save_vehicle_as_action, place / 'B.assembly.json')
print('saved as B:', told()['title'], '| model:', short(panel.model.values.point_locations_csv))
A = place / 'rocket_vehicle.assembly.points.csv'
print(rows(A)[:3])

# another GRIM window: its own vehicle A gets other places for the fasteners, and is saved.
from GRIM_Backend.assembly.panel import FeatureAssemblyPanel
from GRIM_Backend.assembly.workspace import AssemblyWorkspace
from GRIM_Backend.assembly.calculation import workflow
other = FeatureAssemblyPanel(AssemblyWorkspace()); other.set_service(workflow)
def settle2():
    p.pump(lambda: not other.job_is_running() and not other._geometry_preview_pending, 60, 'the other window')
    time.sleep(.05); p.pump(lambda: not other.job_is_running() and not other._geometry_preview_pending, 60, 'the other window')
other._load_recipe_file(str(place / 'rocket_vehicle.assembly.json')); settle2()
moved = place / 'fastener_moved.csv'
text = (place / 'fastener.csv').read_text().splitlines()
moved.write_text('\n'.join([text[0]] + [','.join([c[0], c[1], str(float(c[2]) - 20.0), c[3]]) for c in (l.split(',') for l in text[1:])]) + '\n')
other.use_points('point', 'Fastener', str(moved)); settle2()
other._save_vehicle(); settle2()
print('A in the other window:', other.vehicle_title.text(), rows(A)[:3])

back()
print('B, back in the window:', told())
print('build', build(), told(), asked)
if 'uild' in told()['bar'] and not (place / 'B.grim').exists():
    print('build again', build(), told(), asked)
print('buttons:', [(type(b).__name__, b.text()) for b in panel.findChildren(QPushButton) if b.isVisibleTo(panel) and b.isEnabled()])
print('action:', panel.next_step_action.text(), panel.next_step_action.isVisibleTo(panel))
if panel.next_step_action.isVisibleTo(panel):
    panel.next_step_action.click(); settle()
    print('after the action:', told(), 'buttons:', [(type(b).__name__, b.text()) for b in panel.findChildren(QPushButton) if b.isVisibleTo(panel) and b.isEnabled()])
if not panel.build_button.isEnabled():
    for b in panel.findChildren(QPushButton):
        if b.isVisibleTo(panel) and b.isEnabled() and ('gain' in b.text() or 'ead' in b.text()):
            print('press', b.text()); b.click(); settle(); print(told())
print('build', build(), told(), asked)
B = place / 'B.assembly.points.csv'
print('B.points:', rows(B)[:3])
if (place / 'B.grim').exists():
    print('B.grim against the build of the same entries at first:', differ(rcs(place / 'B.grim'), good), off(rcs(place / 'B.grim'), good))
    panel.show_part('point', 'Fastener'); p.pump(); print('its page shows as Points CSV:', panel.vehicle_feature_controls['point']['csv'].path(), '| B.assembly.json:', {k: v for k, v in json.loads((place / 'B.assembly.json').read_text()).items() if 'locations' in k or 'sources' in k})
print('files', files(place)); print(parts())
done()
