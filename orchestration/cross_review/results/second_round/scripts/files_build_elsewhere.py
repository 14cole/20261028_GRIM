"""1. Open A, type another result name, Build (saved in its own new vehicle C), delete A's files, change one setting, Save. 2. A part whose response is called like the parts file of the result to be built."""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
place = vehicle('ex'); build()
menu(panel.new_vehicle_action); panel._load_recipe_file(str(place / 'rocket_vehicle.assembly.json')); settle()
panel.output_picker.set_path(str(place / 'C.grim')); panel._output_path_changed(); settle(); print('C built:', build(), told()['title'], '|', told()['bar'])
names = lambda f: sorted({w for w in (place / f).read_text().replace('"', ' ').split() if w.endswith('.points.csv') or w.endswith('.lines.csv')})
print('C.assembly.json names', names('C.assembly.json'), '| the window reads', pathlib.Path(panel.model.values.point_locations_csv).name)
for f in place.glob('rocket_vehicle.assembly*'): f.unlink()
panel.show_part('line', 'seam'); p.pump(); panel.vehicle_feature_controls['line']['flip'].click(); settle(); clear(); menu(panel.save_vehicle_action)
print('A deleted, one setting changed, Save:', told()['title'], '|', told()['below'], '|', told()['bar']); print('C.assembly.json names', names('C.assembly.json'))
# 2
place = example('inputs'); shutil.copy(place / 'fastener.grim', place / 'ship_parts.grim'); before = sha(place / 'ship_parts.grim')
use([place / 'rocket.stl', place / 'rocket.grim']); 
menu(panel.new_vehicle_action, given=['Discard']); use([place / 'rocket.stl', place / 'rocket.grim']); inches(); use([place / 'ship_parts.grim', place / 'fastener.csv'])
for name in ('ship.grim', 'ship_vehicle.grim', 'ship_parts.grim', 'rocket.grim'):
    panel.output_picker.set_path(str(place / name)); panel._output_path_changed(); settle(); clear(); ok = panel.build_button.isEnabled() and build('Yes')
    print('result called', name, '->', ok, told()['bar'], '|', told()['below'][:160], '| input unchanged:', sha(place / 'ship_parts.grim') == before, asked[:1])
done()
