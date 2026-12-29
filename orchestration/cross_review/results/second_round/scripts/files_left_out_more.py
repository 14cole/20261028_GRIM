"""More ways in which a part that is left out gets back into the vehicle: units changed after its CSV was saved again; a CSV with more points at other places."""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
def row(name): return next((part.placed, part.used, part.problem) for part in panel.vehicle_parts() if part.name == name)
def units(word):
    panel.coordinate_units.setCurrentIndex(panel.coordinate_units.findData(word)); settle()
place = vehicle('units'); check_part('Fastener', False); print('left out:', row('Fastener'))
time.sleep(.02); (place / 'fastener.csv').write_text((place / 'fastener.csv').read_text().rstrip() + '\nbolt 13,3.0,5.0,0.0\nbolt 14,-3.0,5.0,0.0\n')
QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate)); settle(); clear()
print('CSV saved with 2 more points, nothing clicked:', row('Fastener'), told()['bar'])
print('units now', panel.model.values.coordinate_units); units('meters'); print('meters:', row('Fastener'), told()); units('inches'); print('inches again:', row('Fastener'), told())
print(build('Yes'), told()['bar'])
place = vehicle('shifted'); check_part('Fastener', False)
time.sleep(.02); rows_ = [l.split(',') for l in (place / 'fastener.csv').read_text().splitlines()]
(place / 'fastener.csv').write_text('\n'.join([','.join(rows_[0])] + [f'b{k},{r[1]},{float(r[2]) - 1.5},{r[3]}' for k, r in enumerate(rows_[1:], 1)]) + '\n')
clear(); use([place / 'fastener.csv']); print('all points moved, other names, dropped again:', row('Fastener'), told())
place = vehicle('response'); check_part('Fastener', False)
clear(); use([place / 'fastener.grim']); print('response alone dropped again:', row('Fastener'), told()['below'], p.dialogs)
done()
