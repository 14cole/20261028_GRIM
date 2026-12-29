"""Fastener is unchecked and the vehicle built without it. Its CSV is exported again (other names, 1.5 in further aft) and dropped. Build: the fasteners are all back."""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
def row(name): return next((part.placed, part.used, part.problem) for part in panel.vehicle_parts() if part.name == name)
place = vehicle('ex'); check_part('Fastener', False); build(); without = rcs(panel.output_picker.path()); print('built without Fastener:', row('Fastener'), told()['bar'])
time.sleep(.02); r_ = [l.split(',') for l in (place / 'fastener.csv').read_text().splitlines()]
(place / 'fastener.csv').write_text('\n'.join([','.join(r_[0])] + [f'b{k},{r[1]},{float(r[2]) - 1.5},{r[3]}' for k, r in enumerate(r_[1:], 1)]) + '\n')
clear(); use([place / 'fastener.csv']); print('CSV dropped again:', row('Fastener'), told()['below'], '|', told()['bar'], '| dialogs', p.dialogs, asked)
build('Yes'); print('built again:', told()['bar']); print(off(rcs(panel.output_picker.path()), without), differ(rcs(panel.output_picker.path()), without))
done()
