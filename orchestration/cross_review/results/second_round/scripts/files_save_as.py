"""Rename a vehicle as people do: Open A, Save as B, delete A's files in the Explorer, change something, Save, close. Next day: Open B. What is lost, and is there a way out in the window?"""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
place = vehicle('ex'); build(); right = rcs(place / 'rocket_vehicle.grim')
menu(panel.new_vehicle_action); panel._load_recipe_file(str(place / 'rocket_vehicle.assembly.json')); settle()
menu(panel.save_vehicle_as_action, place / 'B.assembly.json'); print('saved as B:', told()['title'], told()['below'])
named = lambda: {k: v for k, v in json.loads((place / 'B.assembly.json').read_text())['inputs' if 'inputs' in json.loads((place / 'B.assembly.json').read_text()) else 'values'].items() if 'csv' in k} if False else [w for w in (place / 'B.assembly.json').read_text().replace('"', ' ').split() if w.endswith('.points.csv') or w.endswith('.lines.csv')]
print('B.assembly.json names', named()); own = {n: sha(place / n) for n in ('B.assembly.points.csv', 'B.assembly.lines.csv')}
for f in list(place.glob('rocket_vehicle.assembly*')): f.unlink()          # the old ones are deleted
c = panel.vehicle_feature_controls['line']; panel.show_part('line', 'seam'); p.pump(); c['flip'].click(); settle()
print('one setting changed:', told())
clear(); menu(panel.save_vehicle_action); print('Save:', told()['title'], '|', told()['below'], p.dialogs); print('B.assembly.json names', named())
print("B's own points and lines are on the disk, unchanged:", {n: (place / n).exists() and sha(place / n) == s for n, s in own.items()})
menu(panel.new_vehicle_action); panel._load_recipe_file(str(place / 'B.assembly.json')); settle(); print('B opened the next day:', told()); print('   parts', parts())
p.files.append(str(place)); panel.find_files_button.click(); settle(); print('Find files… in its folder:', told()['bar'], '|', told()['below'])
# the ways out that the window offers
for row, shown in enumerate(panel._shown_rows):
    panel.parts_table.selectRow(row); p.pump()
    kind = panel._selected_part[0]
    print('  row', shown[0].key, shown[0].problem, '| page:', [(type(w).__name__, w.text()) for w in panel.findChildren(QPushButton) if w.isVisibleTo(panel) and w.isEnabled()][3:])
clear(); print('its own CSV dropped again:', use([place / 'fastener.csv']), told()['bar'], '|', told()['below'], p.dialogs); print('   parts', parts())
clear(); print('response and CSV dropped again:', use([place / 'fastener.grim', place / 'fastener.csv']), told()['bar'], '|', told()['below'], p.dialogs); print('   parts', parts())
clear(); print("B's own points file dropped:", use([place / 'B.assembly.points.csv']), told()['bar'], '|', told()['below'], p.dialogs); print('   parts', parts())
clear(); print("B's own lines file dropped:", use([place / 'B.assembly.lines.csv']), told()['bar'], '|', told()['below'], p.dialogs); print('   parts', parts())
done()
