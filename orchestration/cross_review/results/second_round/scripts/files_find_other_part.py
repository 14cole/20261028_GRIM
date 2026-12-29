"""Two parts whose files have the same name in folders of their own (latch/part.grim, bolt/part.grim). One folder is moved away.
Find files… in the project folder: which file does the part get, and what is said?"""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
from GRIM_Backend.datasets.grid import RcsGrid
def short(v): return str(v).replace(str(D), 'D')
how = sys.argv[3] if len(sys.argv) > 3 else 'saved'
place = D / 'project'
for sub in ('bolt', 'latch'): (place / sub).mkdir(parents=True)
for n in ('rocket.stl', 'rocket.grim', 'fastener.csv'): shutil.copy(EX / n, place / n)

def scaled(target, factor, finer=1):
    with np.load(EX / 'fastener.grim', allow_pickle=False) as archive:
        content = {key: archive[key] for key in archive.files}
    for key, value in list(content.items()):
        if key in ('rcs_complex', 'rcs_real', 'rcs_imag'): content[key] = (value * factor).astype(value.dtype)
        elif key == 'rcs_power': content[key] = (value * abs(factor) ** 2).astype(value.dtype)
    if finer > 1:       # more azimuths, so that the file is as large as a real one
        az = content['azimuths']; n = len(az)
        step = (az[1] - az[0]) / finer
        at = az[0] + step * np.arange(n * finer)          # all the way around
        around = np.append(az, az[0] + 360.0)
        for key, value in list(content.items()):
            if getattr(value, 'shape', ())[:1] == (n,) and key != 'azimuths':
                flat = value.reshape(n, -1); flat = np.concatenate([flat, flat[:1]])
                mixed = [np.interp(at, around, flat[:, k].real) + (1j * np.interp(at, around, flat[:, k].imag) if np.iscomplexobj(flat) else 0) for k in range(flat.shape[1])]
                content[key] = np.stack(mixed, 1).reshape((len(at),) + value.shape[1:]).astype(value.dtype)
        content['azimuths'] = at.astype(az.dtype)
    with target.open('wb') as out: np.savez(out, **content)

finer = 400 if how.startswith('large') else 1
scaled(place / 'bolt/part.grim', 1.0, finer)
scaled(place / 'latch/part.grim', 10.0, finer)          # 20 dB stronger
print('sizes', (place / 'bolt/part.grim').stat().st_size, (place / 'latch/part.grim').stat().st_size)
rows = (place / 'fastener.csv').read_text().splitlines()
(place / 'latch/latch.csv').write_text('\n'.join([rows[0], 'latch 1,3.0,-5.0,0.0', 'latch 2,-3.0,-5.0,0.0']) + '\n')
use([place / 'rocket.stl', place / 'rocket.grim']); inches()
use([place / 'bolt/part.grim', place / 'fastener.csv'])
use([place / 'latch/part.grim', place / 'latch/latch.csv'])
print(parts()); print({k: short(v) for k, v in panel.model.values.point_datasets.items()})
print('build', build(), told())
first = rcs(panel.output_picker.path())
# the folder of the bolt goes into a library on another drive
library = D / 'library'; library.mkdir()
shutil.move(place / 'bolt', library / 'bolt')
vehicle_file = panel._recipe_path
menu(panel.new_vehicle_action)
panel._load_recipe_file(str(vehicle_file)); settle()
print('bolt/ moved away, the vehicle opened again:', told()); print('  ', parts())
p.files.append(str(place)); panel.find_files_button.click(); settle()
print('Find files… in the project folder:', told()); print('  ', parts()); print('  ', {k: short(v) for k, v in panel.model.values.point_datasets.items()})
if build():
    print('build:', told(), asked)
    print('against the right one', differ(rcs(panel.output_picker.path()), first), off(rcs(panel.output_picker.path()), first))
print('  notes shown:', [l.text() for l in panel.findChildren(QLabel) if l.isVisibleTo(panel) and 'part.grim' in l.text()])
done()
