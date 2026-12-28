"""UPD-153: vehicles that a version before it saved, opened now: a rocket whose fins are sheets, with features on the tube and on a fin.

    PYTHONPATH=orchestration/checks python saved_before.py CHECKOUT OUT FILES save|open FOLDER

save, with the version before: builds the vehicles and keeps them, their files and their fields in FOLDER.
open, with the new one: opens and builds them. All give the field of before, except a feature on a fin in the mirror plane with Mirror checked:
there the image on the other side counts now, too, which UPD-153 says.
"""
import json
import shutil
import sys
from pathlib import Path

what_now, kept_153 = sys.argv[4], Path(sys.argv[5]).resolve()
sys.argv[4:] = ['none']
HERE_saved = Path(__file__).resolve().parent
__file__ = str(HERE_saved / 'two_sides.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_153 in mine_153:')[0], __file__, 'exec'), globals())

#         name: (kind, where the points are, mirror, how the fins are drawn)
VEHICLES = {
    'seam on the tube': ('seam', 'tube', False, 'one side'), 'seam on the tube, mirrored': ('seam', 'tube', 'x', 'one side'),
    'latch on the tube, mirrored': ('latch', 'tube', 'x', 'one side'),
    'seam on the fin': ('seam', 1., False, 'one side'), 'seam on its other side': ('seam', -1., False, 'one side'),
    'latch on the fin': ('latch', 1., False, 'both sides'),
    'seam on the fin, mirrored': ('seam', 1., 'x', 'one side'), 'latch on the fin, mirrored': ('latch', 1., 'x', 'both sides'),
    'seam on the fin, mirrored across z': ('seam', 1., 'z', 'both sides'),
}


def put_together(kind, where, mirror, drawn):
    quiet_drop(lambda: body(drawn))
    if where == 'tube':
        table('it.csv', [(3.93701, 3.9, 0.), (3.93701, 27., 0.)]) if kind == 'seam' else shutil.copy(files / 'latches.csv', D / 'it.csv')
        if kind == 'latch':
            rows = [row.split(',') for row in (files / 'latches.csv').read_text().split()[1:]]
            table('it.csv', [row for row in rows if float(row[0]) > 0], 'x,y,z,angle')
    else:
        (seam_csv if kind == 'seam' else spot_csv)('it.csv', 0, where)
    return add('it.csv', 'joint.grim', mirror=mirror) if kind == 'seam' else add_piece('it.csv', 'latch.grim', 'Latch', mirror)


if what_now == 'save':
    kept_153.mkdir(parents=True)
    quiet_drop(lambda: body('one side')); alone, _ = built('alone.grim')
    fields = {'the body': alone}
    for number, (name, given) in enumerate(VEHICLES.items()):
        said = put_together(*given)
        file = D / f'vehicle_{number}.assembly.json'
        panel.save_recipe_path(file)
        field, status = built('built.grim')
        print('      ', name, '| refused:' if said else '', said, '|', [each[0] for each in names().values()], '| built' if field is not None else status[:200])
        if field is not None:
            fields[name] = field
        for each in list(D.glob('*.csv')) + list(D.glob('*.stl')) + list(D.glob('*.grim')):         # the next vehicle writes over it.csv
            (kept_153 / f'v{number}').mkdir(exist_ok=True); shutil.copy(each, kept_153 / f'v{number}' / each.name)
        text = json.dumps(json.loads(file.read_text(encoding='utf-8')))
        (kept_153 / f'v{number}' / file.name).write_text(text.replace(json.dumps(str(D))[1:-1], json.dumps(str(kept_153 / f'v{number}'))[1:-1]), encoding='utf-8')
    np.savez(kept_153 / 'fields.npz', **fields)
    say(True, f'{len(fields) - 1} vehicles saved')
else:
    before = np.load(kept_153 / 'fields.npz')
    quiet_drop(lambda: body('one side'))                    # mirrored() reads the angles of its body file
    alone = before['the body']
    for number, (name, given) in enumerate(VEHICLES.items()):
        if name not in before:
            continue
        panel._recipe_dirty = False
        panel.load_recipe_path(kept_153 / f'v{number}' / f'vehicle_{number}.assembly.json'); settle()
        placed = [each[0] for each in names().values()]
        field, status = built('opened.grim')
        if field is None:
            say(False, f'{name}: {placed} {status[:300]}')
            continue
        was, now = before[name] - alone, field - alone
        size, (kind, where, mirror, _) = np.abs(was).max(), given
        off = np.abs(now - was).max() / size
        if where != 'tube' and mirror == 'x' and off >= 1e-9:   # a version that has UPD-153 already gives the same field
            image = np.abs(now - was - mirrored(was, 'x')).max() / size
            say(image < 1e-4, f'{name}: {placed}, the image on the other side counts now, too, as UPD-153 says: its field is the mirror image, {image:.1e} off')
        else:
            say(off < 1e-9, f'{name}: {placed}, the field of before, {off:.1e} off')
for problem in p.problems:
    wrong += 1
    print('WRONG', problem['where'], problem['error'], problem.get('trace', '')[-1200:])
print(f'=== {wrong} WRONG', flush=True)
from probe_kit import leave
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(1 if wrong else 0)
