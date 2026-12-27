"""UPD-123: vehicles saved by the version before, with points from a placement CSV and by hand, open in the new one and give the same field bit for bit.

    PYTHONPATH=orchestration/checks python older.py CHECKOUT OUT make FOLDER     # in the version before
    PYTHONPATH=orchestration/checks python older.py CHECKOUT OUT open FOLDER     # in the new one, on a copy of the folder
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

what, folder = sys.argv[3], Path(sys.argv[4]).resolve()
probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
exec(compile(source[source.index('def type_in('):source.index('def hand_truth(')], str(probe), 'exec'))


def numbers(path):
    data = np.load(path, allow_pickle=False)
    return {name: data[name] for name in data.files if data[name].ndim and data[name].dtype.kind in 'fciuU'}


def same(name, one, two):
    fine = one.keys() == two.keys() and all(np.array_equal(one[k], two[k], equal_nan=one[k].dtype.kind in 'fc') for k in one)
    print('right' if fine else 'WRONG', name, one['rcs_power'].shape if 'rcs_power' in one else list(one)[:4])


def parts():
    return [(part.kind, part.label, part.placed, part.problem) for part in panel.vehicle_parts()]


def save(name):
    p.files.append(p.work / f'{name}.assembly.json')
    panel.save_recipe_as_button.click()
    settle()


VEHICLES = 'csv', 'by_hand', 'changed', 'level'
if what == 'make':
    body_file('body.grim'); point_file('ball.grim', 'ball'); point_file('wire.grim', 'wire'); seam_file('seam.grim'); write_stl('body.stl', deck_body())
    write_points('points.csv')
    # A piece that stays where it was solved: the ball at its place on the vehicle, seen by the vehicle's own angles.
    body_file('scoop.grim', scale=.05)
    with p.step('points from a CSV'):
        start_vehicle()
        add_from_csv('point', 'points.csv')
        for name in ('ball', 'wire'):
            set_response('point', name, f'{name}.grim')
        panel.show_part('point', 'ball')
        controls = panel.vehicle_feature_controls['point']
        getattr(controls['mirror'], 'box', controls['mirror']).setChecked(True); settle()
        panel.show_part('point', 'wire')
        choose(controls['model'], False) if controls['model'].findData(False) >= 0 else print('   illumination:', [controls['model'].itemData(i) for i in range(controls['model'].count())])
        panel.model.set_part_settings('point', 'wire', gain_db=-6.) if hasattr(panel.model, 'set_part_settings') else None
        settle()
        add_line('joint', 'joint', JOINT, 'seam.grim')
        left = panel.spatial_feature_tree.findItems('left', Qt.MatchExactly | Qt.MatchRecursive)
        if left:
            left[0].setCheckState(2, Qt.Unchecked); settle()
        print('parts:', parts())
        build('csv_total.grim')
        save('csv')
    with p.step('points by hand'):
        def rivets(dialog):
            dialog.name_edit.setText('rivets')
            dialog.response_edit.setText(str(p.work / 'ball.grim'))
            type_in(dialog.position_fields, np.divide((-.1, -.4, .1), INCH))
            dialog.count_spin.setValue(3)
            type_in(dialog.spacing_fields, np.divide((.06, .05, 0), INCH))

        start_vehicle()
        add_by_hand('point', rivets)
        print('parts:', parts())
        build('by_hand_total.grim')
        save('by_hand')
    with p.step('a CSV that the window changed'):
        # Two CSVs, one after the other: the window writes one of its own.
        write_points('first.csv', {'deck': PLACES['deck']}); write_points('second.csv', {'antenna': PLACES['antenna']})
        start_vehicle()
        for name in ('first.csv', 'second.csv'):
            panel.add_point_csv(str(p.work / name)); settle()
        for name in ('ball', 'wire'):
            set_response('point', name, f'{name}.grim')
        print('parts:', parts())
        build('changed_total.grim')
        save('changed')
    with p.step('a cut at elevation 0'):
        # Three parts on top are seen edge-on by the whole cut. They count there since UPD-124.
        body_file('body.grim', el=np.array([0., 10., 35.]))
        start_vehicle()
        add_from_csv('point', 'points.csv')
        for name in ('ball', 'wire'):
            set_response('point', name, f'{name}.grim')
        print('parts:', parts())
        build('level_total.grim')
        save('level')
        (p.work / 'body.grim').rename(p.work / 'level_body.grim')
        body_file('body.grim')
    for problem in p.problems:
        print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-700:])
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(p.work, folder, ignore=shutil.ignore_patterns('home'))
    drafts = p.work / 'home' / 'localappdata' / 'GRIM'
    if drafts.is_dir():
        shutil.copytree(drafts, folder / 'GRIM')
    (folder / 'was.txt').write_text(str(p.work))
    print('made', sorted(f.name for f in folder.iterdir() if f.is_file()))
else:
    was = (folder / 'was.txt').read_text()
    shutil.copytree(folder, p.work, dirs_exist_ok=True)
    if (folder / 'GRIM').is_dir():
        shutil.copytree(folder / 'GRIM', p.work / 'home' / 'localappdata' / 'GRIM', dirs_exist_ok=True)
    for name in VEHICLES:
        if name == 'level':
            (p.work / 'level_body.grim').replace(p.work / 'body.grim')
        recipe = p.work / f'{name}.assembly.json'
        text = recipe.read_text(encoding='utf-8')
        print(f'--- {name}: version', json.loads(text)['version'], '| paths that leave its folder:', was in text)
        recipe.write_text(text.replace(json.dumps(was)[1:-1], json.dumps(str(p.work))[1:-1]), encoding='utf-8')
        before = {file: numbers(p.work / file) for file in (f'{name}_total.grim', f'{name}_total_parts.grim')}
        with p.step(name):
            open_recipe(recipe.name)
            print('status:', panel.status_label.text(), '| next:', panel.next_step_label.text())
            print('parts:', parts())
            for part in panel.vehicle_parts():
                if part.kind != 'point':
                    continue
                panel.show_part('point', part.name)
                settle()
                controls = panel.vehicle_feature_controls['point']
                shown = {}
                for key, widget in controls.items():
                    for read in ('path', 'text', 'currentText', 'value', 'isChecked'):
                        if callable(getattr(widget, read, None)):
                            shown[key] = getattr(widget, read)()
                            break
                print('   page of', part.label, shown)
                if os.environ.get('SHOTS'):
                    window.resize(1280, 720); p.pump()
                    window.grab().save(str(p.out / f'{name}_{part.name}.png'))
            for file in before:
                (p.work / file).unlink()
            build(f'{name}_total.grim')
            for file, one in before.items():
                two = numbers(p.work / file)
                if name == 'level' and EDGE_ON:
                    level = np.asarray(one['elevations']) == 0
                    pick = lambda data: {key: values[:, ~level] if values.ndim == 4 else values for key, values in data.items()}
                    one, two = pick(one), pick(two)
                same(f'{file}, built in the window' + (', all but elevation 0' if name == 'level' and EDGE_ON else ''), one, two)
            if name == 'level':
                three = ('deck', 'left', 'antenna')
                view = looks(AZ, [0.])
                truth = np.stack([point_truth(view, f, [PLACES[each] for each in three], behind_block) for f in GHZ], 2)[:, 0]
                found = (field('level_total.grim') - field('body.grim'))[:, 0]
                print('right' if np.abs(found - truth).max() <= 1e-3 * max(np.abs(truth).max(), 1e-6) else 'WRONG', f'the cut at elevation 0: off by {np.abs(found - truth).max():.1e}, strongest {np.abs(truth).max():.1e}')
        for problem in p.problems:
            print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
        p.problems.clear()
        with p.step(f'{name} without the window'):
            for file in before:
                (p.work / file).unlink()
            run = subprocess.run([sys.executable, '-m', 'GRIM_Backend.assembly.headless', '--quiet', 'run', str(recipe), '--acknowledge-warnings'],
                                 cwd=p.tree, env=dict(os.environ, PYTHONPATH=''), capture_output=True, text=True)
            print('without the window: ended with', run.returncode, run.stdout.strip()[-200:], run.stderr.strip()[-300:])
            for file, one in before.items():
                if (p.work / file).is_file() and not (name == 'level' and EDGE_ON):
                    same(f'{file}, built without the window', one, numbers(p.work / file))
    for problem in p.problems:
        print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
sys.stdout.flush()
from probe_kit import leave
leave(0)
