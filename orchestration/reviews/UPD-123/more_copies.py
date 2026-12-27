"""UPD-123: looks straight down on a copy, a part that first stayed in place, the build without the window, and copies of a part from the PO solver
against the PO solver's result of the whole body with these parts in its mesh.

    PYTHONPATH=orchestration/checks python more_copies.py CHECKOUT OUT
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
exact = (HERE / 'copies.py').read_text(encoding='utf-8')
__file__ = str(HERE / 'copies.py')
exec(compile(exact[:exact.index('began = time.time()')], __file__, 'exec'))
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

began = time.time()
solved('latch.grim')
write_stl('body.stl', deck_body())
az, el = np.arange(0., 360., 10.), np.array([0., 45., 90.])
body_file('body.grim', az, el)
BODY = field('body.grim')
places = [((.05, -.12, .1), UP, turned(UP, 20.)), ((-.1, -.3, .1), UP, turned(UP, 250.)), ((-.2, -.3, .02), (-1, 0, 0), turned((-1, 0, 0))),
          ((.2, .3, .3), (1, 0, 0), turned((1, 0, 0), roll=(0, 1., 1.))), ((.05, .5, 0.), (0, 1, 0), turned((0, 1, 0), roll=(1., 0, 0)))]
ROLL = [','.join(repr(float(v)) for v in (*np.divide(at, INCH), *turn[:, 0])) for at, _normal, turn in places]


def headless(name):
    """Build the saved vehicle without the window, and compare with what the window wrote."""
    p.files.append(p.work / f'{name}.assembly.json'); panel.save_recipe_as_button.click(); settle()
    outputs = [p.work / f'{name}.grim', p.work / f'{name}_parts.grim']
    before = [field(path.name) for path in outputs]
    for path in outputs:
        path.unlink()
    run = subprocess.run([sys.executable, '-m', 'GRIM_Backend.assembly.headless', '--quiet', 'run', str(p.work / f'{name}.assembly.json'), '--acknowledge-warnings'],
                         cwd=p.tree, env=dict(os.environ, PYTHONPATH=''), capture_output=True, text=True)
    same = all(path.is_file() and np.array_equal(field(path.name), one) for path, one in zip(outputs, before))
    print('right' if same else 'WRONG', f'{name} without the window: ended with {run.returncode}, the same numbers', '' if same else run.stdout[-400:] + run.stderr[-600:])


with p.step('straight down and straight on'):
    start_vehicle()
    print('window:', add_copies('latch', 'latch.grim', ROLL, 'x,y,z,roll_x,roll_y,roll_z'))
    found = build('poles.grim') - BODY
    wanted = truth(places, behind_block, az, el)
    right('five copies, seen along their own outward directions too', found, wanted)
    for index, label in enumerate(('level', '45 deg up', 'straight down')):
        right(f'   {label}', found[:, index], wanted[:, index])
    headless('poles')

with p.step('first in place, then copies'):
    start_vehicle()

    def answer(dialog):
        dialog.pickers['response'].set_path(str(p.work / 'latch.grim')); dialog.pickers['response'].editing_finished.emit()
        dialog.name_edit.setText('latch'); dialog.accept()
        return dialog.result()

    p.on_dialog['SolidDialog'] = answer
    panel.add_part_actions['piece'].trigger(); settle()
    print('in place:', panel.status_label.text(), '| next:', panel.next_step_label.text())
    right('where it was solved', build('in_place.grim') - BODY, truth([((0, 0, 0), UP, turned(UP, 90.))], None, az, el, one_sided=False))
    (p.work / 'later.csv').write_text('\n'.join(['x,y,z,roll_x,roll_y,roll_z', *ROLL]) + '\n')
    panel.show_part('piece', 'latch'); settle()
    page = panel.piece_page
    page.csv.set_path(str(p.work / 'later.csv')); page.csv.editing_finished.emit(); settle()
    print('a CSV on its page:', panel.status_label.text(), '| parts', [(part.kind, part.label, part.placed) for part in panel.vehicle_parts()[1:]])
    right('at the points', build('later.grim') - BODY, wanted)
    panel.show_part('point', 'latch'); settle()
    edit = panel.vehicle_feature_controls['point']['csv']
    edit.set_path(''); edit.editing_finished.emit(); settle()
    print('no CSV now:', panel.status_label.text(), '| parts', [(part.kind, part.label, part.placed) for part in panel.vehicle_parts()[1:]])
    right('in place again', build('back.grim') - BODY, truth([((0, 0, 0), UP, turned(UP, 90.))], None, az, el, one_sided=False))
    headless('back')

# Takes 100 s: only with "po" behind the folder. The skin below a small block is a small part of a large triangle, which the PO solver divides
# into pieces that are too coarse for it (up to a third of the block's own area); that shows in VV and HH alike, not in VH.
if 'po' in sys.argv:
  with p.step('a part from the PO solver'):
    def block(low, high):
        x, y, z = zip(low, high)
        c = np.array([[a, b, d] for a in x for b in y for d in z], float)
        sides = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return np.array([c[list(t)] for a, b, d, e in sides for t in ((a, b, d), (a, d, e))])

    # A wedge that is different in every direction; it stands on the plane z = 0 of its own model.
    wedge = block((-.04, -.015, 0.), (.06, .03, .03))
    wedge[np.isclose(wedge[..., 0], .06) & np.isclose(wedge[..., 2], .03)] += [-.02, .01, -.012]
    plate = block((-.35, -.35, -.05), (.35, .35, 0.))
    step = 2.
    own_az, own_el = np.arange(0., 360., step), np.arange(0., 90. + step, step)

    def po(name, mesh, a, e):
        write_stl(name + '.stl', mesh)
        estimate_body_from_mesh(p.work / f'{name}.stl', units='meters', output_grim=p.work / f'{name}.grim', frequencies_ghz=[3.], azimuths_deg=a, elevations_deg=e, bounces=1)
        return RcsGrid.load(str(p.work / f'{name}.grim'))

    po('with', np.concatenate([plate, wedge]), own_az, own_el).coherent_subtract(po('without', plate, own_az, own_el)).save(str(p.work / 'wedge.grim'))
    box, a, e = block((-.5, -.8, -.2), (.5, .8, .1)), np.arange(0., 360., 15.), np.array([30., 50., 90.])
    spots = [((.2, .4, .1), 40.), ((-.2, -.3, .1), 205.)]

    def put(at, angle):
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        return wedge @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T + at

    whole = po('whole', np.concatenate([box, *(put(np.array(at), angle) for at, angle in spots)]), a, e)
    po('box', box, a, e)
    print('solved', round(time.time() - began, 1), 's', flush=True)
    panel.clear_all(); settle()
    browse(panel.base_picker, 'box.grim')
    browse(panel.surface_picker, 'box.stl'); choose(panel.surface_units, 'meters'); choose(panel.coordinate_units, 'meters')
    print('window:', add_copies('wedge', 'wedge.grim', [','.join(map(repr, (*at, angle))) for at, angle in spots], 'x,y,z,angle'), '| next:', panel.next_step_label.text())
    total = build('po.grim')
    from_mesh = np.asarray(whole.rcs) / np.sqrt(4 * np.pi) if hasattr(whole, 'rcs') else field('whole.grim')
    order = [str(each) for each in RcsGrid.load(str(p.work / 'po.grim')).polarizations], [str(each) for each in whole.polarizations]
    print('channels', order)
    alone = field('box.grim')
    for channel, name in enumerate(order[1]):
        one, two = total[..., order[0].index(name)] - alone[..., channel], field('whole.grim')[..., channel] - alone[..., channel]
        print(f'   {name}: parts from the mesh {np.abs(two).max():.4f} m at most, copies differ by {np.abs(one - two).max():.4f} m at most, {np.sqrt(np.mean(np.abs(one - two) ** 2)):.5f} m on average')
        for index, up in enumerate(e):
            print(f'      {up:.0f} deg up: {np.abs(two[:, index]).max():.4f}, differ by {np.abs(one - two)[:, index].max():.4f}')

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-1000:])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
