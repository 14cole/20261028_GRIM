"""UPD-123: what can happen to a part with copies in the window: other units, a file that lacks something, points taken away and given back,
some left out, saved, moved to another folder, opened again. Built fields are judged against the exact ones of copies.py.

    PYTHONPATH=orchestration/checks python window_cases.py CHECKOUT OUT
"""
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
exact = (HERE / 'copies.py').read_text(encoding='utf-8')
__file__ = str(HERE / 'copies.py')
exec(compile(exact[:exact.index('began = time.time()')], __file__, 'exec'))
began = time.time()
solved('latch.grim')
body_file('body.grim'); write_stl('body.stl', deck_body()); seam_file('seam.grim')
BODY = field('body.grim')
DECK = [((.05, -.1, .1), UP, 0.), ((-.1, -.3, .1), UP, 250.), ((.1, .35, .4), UP, None)]
controls = lambda: panel.vehicle_feature_controls['point']
parts = lambda: [(part.kind, part.label, part.placed, part.problem) for part in panel.vehicle_parts()[1:]]


def tell(what, *more):
    print(f'{what}: "{panel.status_label.text()}" next "{panel.next_step_label.text()}" parts {parts()}', *more, flush=True)


def fresh(places=DECK, response='latch.grim'):
    start_vehicle()
    return add_copies('latch', response, rows(places), 'x,y,z,angle')


def tried(what, action):
    try:
        action()
    except Exception as error:
        print(f'{what}: {type(error).__name__}: {error}')
    settle()


with p.step('units'):
    fresh()
    choose(panel.coordinate_units, 'millimeters')
    tell('read as millimeters')
    panel.show_part('point', 'latch'); print('   page:', controls()['notice'].text(), '|', controls()['fix'].text(), controls()['fix'].isVisible())
    choose(panel.coordinate_units, 'inches')
    tell('and back')
    right('inches again', build('units.grim') - BODY, truth(of(DECK), behind_block))

with p.step('a file that lacks something'):
    whole = RcsGrid.load(str(p.work / 'latch.grim'))

    def less(name, keep_f=slice(None), keep_az=slice(None), keep_el=slice(None), channels_=('VV', 'HH', 'VH')):
        pols = [str(each) for each in whole.polarizations]
        pick = [pols.index(each) if each in pols else pols.index('HV') for each in channels_]
        values = whole.rcs[keep_az][:, keep_el][:, :, keep_f][..., pick]
        RcsGrid(whole.azimuths[keep_az], whole.elevations[keep_el], whole.frequencies[keep_f], list(channels_), rcs=values,
                units=whole.units, extra=whole.extra).save(str(p.work / name))

    az_, el_ = np.asarray(whole.azimuths), np.asarray(whole.elevations)
    print('the whole file: azimuths', az_[[0, -1]], len(az_), 'elevations', el_[[0, -1]], len(el_), 'channels', list(whole.polarizations), 'extra', sorted(whole.extra or {})[:12])
    less('one_frequency.grim', keep_f=slice(0, 1))
    less('half_turn.grim', keep_az=az_ <= 180)
    less('from_10_up.grim', keep_el=el_ >= 10)
    less('to_80.grim', keep_el=el_ <= 80)
    less('no_cross.grim', channels_=('VV', 'HH'))
    less('only_vv.grim', channels_=('VV',))
    for name in ('one_frequency', 'half_turn', 'from_10_up', 'to_80', 'no_cross', 'only_vv'):
        said = fresh(response=f'{name}.grim')
        tell(name, '| window:', said)
        if panel.build_button.isEnabled() and panel.vehicle_parts()[1:]:
            failures.clear()
            try:
                found = build(f'{name}_built.grim')
                right(f'   built with {name}', found - BODY, truth(of(DECK), behind_block))
            except Exception as error:
                print('   not built:', str(error)[:700])

with p.step('points taken away and given back'):
    # The solved part holds elevations 0 to 90, so in place it can only be seen from above.
    body_file('body.grim', el=EL[1:])
    above = field('body.grim')
    fresh()
    panel.show_part('point', 'latch')
    edit = controls()['csv']
    edit.set_path(''); edit.editing_finished.emit(); settle()
    tell('the CSV field emptied')
    page = panel.piece_page
    print('   its page now:', panel._selected_part, '|', page.name_edit.text(), '|', page.csv.path(), '|', page.info.text())
    right('in place', build('in_place.grim') - above, truth([((0, 0, 0), UP, turned(UP, 90.))], el=EL[1:], one_sided=False))
    page.csv.set_path(str(p.work / 'latch_copies.csv')); page.csv.editing_finished.emit(); settle()
    tell('points given again')
    right('copies again', build('again.grim') - above, truth(of(DECK), behind_block, el=EL[1:]))
    body_file('body.grim')

with p.step('some left out'):
    fresh()
    instance = panel.model.point_instances[1][0]
    panel.model.set_feature_instance_enabled('point', instance, False)
    settle()
    tell('the second left out')
    kept = [DECK[0], DECK[2]]
    right('two of three', build('two.grim') - BODY, truth(of(kept), behind_block))
    more = [((.12, .02, .1), UP, 10.), *DECK]
    (p.work / 'latch_copies.csv').write_text('x,y,z,angle\n' + '\n'.join(rows(more)) + '\n')
    panel.show_part('point', 'latch'); panel._update_workflow_readiness()
    print('   notice:', controls()['notice'].text(), '|', controls()['fix'].text())
    controls()['fix'].click(); settle()
    tell('a new first row')
    right('the same one is left out', build('three.grim') - BODY, truth(of([more[0], *kept]), behind_block))
    p.files.append(p.work / 'left.assembly.json'); panel.save_recipe_as_button.click(); settle()

with p.step('moved to another folder'):
    other = p.work / 'other place'
    other.mkdir()
    for name in ('left.assembly.json', 'latch.grim', 'latch_copies.csv', 'body.grim', 'body.stl'):
        shutil.copy(p.work / name, other / name)
    for own in p.work.glob('left_point*.csv'):
        shutil.copy(own, other / own.name)
    hidden = p.work / 'hidden'; hidden.mkdir()
    for name in ('latch.grim', 'latch_copies.csv', 'body.grim', 'body.stl', *[own.name for own in p.work.glob('left_point*.csv')]):
        shutil.move(p.work / name, hidden / name)
    open_recipe('other place/left.assembly.json')
    tell('opened from the other folder')
    print('   its files:', [str(Path(panel.points_source('point', 'latch')).name), panel.changed_sources() if hasattr(panel, 'changed_sources') else ''])
    right('from the other folder', build('moved.grim') - BODY, truth(of([more[0], *kept]), behind_block))
    (other / 'latch_copies.csv').unlink()
    open_recipe('other place/left.assembly.json')
    tell('without the points CSV')
    panel.show_part('point', 'latch'); panel._update_workflow_readiness()
    print('   page: field', controls()['csv'].path(), '| notice', controls()['notice'].text(), '|', controls()['fix'].text(), controls()['fix'].isVisible())
    right('built from its own copy of the points', build('own.grim') - BODY, truth(of([more[0], *kept]), behind_block)) if panel.build_button.isEnabled() else print('   can not be built')
    for each in hidden.iterdir():
        shutil.move(each, p.work / each.name)

with p.step('the same file twice'):
    fresh(DECK[:1])
    print('again as another part:', add_copies('second', 'latch.grim', rows(DECK[1:]), 'x,y,z,angle'))
    tell('two parts')
    right('two parts of one file', build('twice.grim') - BODY, truth(of(DECK), behind_block))
    print('and the same points again:', add_copies('third', 'latch.grim', rows(DECK[1:]), 'x,y,z,angle'))
    tell('three parts')

with p.step('a dataset that is open in GRIM'):
    window.table.setRowCount(0) if False else None
    print('choices:', [action.text() for action in panel.vehicle_feature_controls['point']['response'].button.menu().actions()][:8] if hasattr(panel.vehicle_feature_controls['point']['response'], 'button') else type(panel.vehicle_feature_controls['point']['response']))

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-1000:])
print('dialogs:', [str(each)[:300] for each in p.dialogs[-8:]])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
