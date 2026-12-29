"""A project folder with vehicle, sources and result is moved as a whole / copied and the first one kept and changed / moved by half. What does the opened vehicle use?"""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
def short(v): return str(v).replace(str(D), 'D')
def used(): v = panel.model.values; return {k: short(x) for k, x in dict(body=v.base_grim, mesh=v.surface_mesh, pts=v.point_locations_csv, **v.point_datasets, **v.line_datasets, out=v.output_grim, src=v.point_sources.get('Fastener', {}).get('path')).items()}
def opened(path): menu(panel.new_vehicle_action, given=['Discard']); panel._load_recipe_file(str(path)); settle()
def scale(path, factor):
    with np.load(path, allow_pickle=False) as a: c = {k: a[k] for k in a.files}
    for k, v in list(c.items()):
        if k in ('rcs_complex', 'rcs_real', 'rcs_imag'): c[k] = (v * factor).astype(v.dtype)
        elif k == 'rcs_power': c[k] = (v * factor ** 2).astype(v.dtype)
    with open(path, 'wb') as out: np.savez(out, **c)
project = D / 'project v1'; (project / 'parts').mkdir(parents=True); (project / 'vehicles').mkdir()
for n in ('rocket.stl', 'rocket.grim'): shutil.copy(EX / n, project / n)
for n in ('fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv'): shutil.copy(EX / n, project / 'parts' / n)
use([project / 'rocket.stl', project / 'rocket.grim', *(project / 'parts' / n for n in ('fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv'))]); inches()
panel.output_picker.set_path(str(project / 'vehicles/ship.grim')); panel._output_path_changed(); settle()
print('build', build(), told()['bar']); v1 = rcs(project / 'vehicles/ship.grim')
# 1. the project is copied as v2; in v2 the fastener is solved again, 10 times stronger; v1 stays where it is
shutil.copytree(project, D / 'project v2'); two = D / 'project v2'
scale(two / 'parts/fastener.grim', 10.0)
opened(two / 'vehicles/ship.assembly.json'); print('copy of the project, opened from v2:', told()); print('   ', used())
build('Yes'); print('   built', told()['bar'], '| v1 untouched', np.array_equal(rcs(project / 'vehicles/ship.grim'), v1), '| v2 differs from v1', differ(rcs(two / 'vehicles/ship.grim'), v1))
# 2. only the folder of the vehicles is copied into v3, whose own files are beside it as before
three = D / 'project v3'; shutil.copytree(project, three); shutil.rmtree(project / 'parts')
opened(three / 'vehicles/ship.assembly.json'); print('v3, while parts of v1 are gone:', told()); print('   ', used())
# 3. the vehicle file alone is taken to another folder (with its points), all else stays
four = D / 'elsewhere/deep'; four.mkdir(parents=True)
for f in (three / 'vehicles').glob('ship.assembly*'): shutil.copy2(f, four / f.name)
opened(four / 'ship.assembly.json'); print('the vehicle file alone in another folder:', told()); print('   ', used())
# 4. the vehicle file is moved one folder deeper: its relative names then hit other files of the same name
five = D / 'project v5'; shutil.copytree(three, five); inner = five / 'parts/old'; inner.mkdir()
for f in (five / 'vehicles').glob('ship.assembly*'): shutil.move(f, inner / f.name)
shutil.copy(five / 'rocket.stl', five / 'parts/rocket.stl')
opened(inner / 'ship.assembly.json'); print('one folder deeper:', told()); print('   ', used())
done()
