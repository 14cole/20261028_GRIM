"""UPD-118: a vehicle saved by the version before opens in the new one, and builds the same field.

    PYTHONPATH=orchestration/checks python older_vehicle.py TREE OUT make FOLDER     # in main
    PYTHONPATH=orchestration/checks python older_vehicle.py TREE OUT open FOLDER     # in the new version

The vehicle has points and a line with mirror images, a wing on both sides, a point left out and entered looks.
"""
import shutil
import sys
from pathlib import Path

what, folder = sys.argv[3], Path(sys.argv[4])
probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
text = probe.read_text(encoding='utf-8')


def part(begin, end):
    exec(compile(text[text.index(begin):text.index(end)], str(probe), 'exec'), globals())


part('"""', '# --- features placed from CSV files')
part('# --- wings made of 2-D sections', "with p.step('rod wing')")
part('# --- the Assembly tab', "with p.step('a vehicle built in the tab')")

if what == 'make':
    with p.step('make'):
        write_lines('lines.csv', line_rows('joint', 'seam', ((.05, -.45, .1), (.15, -.2, .1), (.08, .12, .1)), [UP] * 3))   # on one side
        start_vehicle()
        add_from_csv('point', 'points.csv')
        add_from_csv('line', 'lines.csv')
        for kind, name in (('point', 'ball'), ('point', 'wire'), ('line', 'seam')):
            set_response(kind, name, f'{name}.grim')
        for kind, name in (('point', 'ball'), ('line', 'seam')):
            panel.show_part(kind, name)
            panel._change_part_settings(kind, mirror=True)
            settle()
        p.files.append([p.work / 'rod.geo'])
        panel.add_part_actions['wing'].trigger()
        page = panel.wing_page
        for column, end in enumerate([np.divide(ROD[key], INCH) for key in ('root', 'tip')], 1):
            page.table.item(0, column).setText(', '.join(repr(float(v)) for v in end))
        choose(page.geometry_units, 'meters')
        page.mirror.setChecked(True)
        settle()
        left = panel.spatial_feature_tree.findItems('left', Qt.MatchExactly | Qt.MatchRecursive)[0]
        left.setCheckState(2, Qt.Unchecked)
        settle()
        panel.study_fields['study_azimuths_deg'].setText('15, 45, 125, 235')
        panel.study_fields['study_azimuths_deg'].editingFinished.emit()
        settle()
        p.files.append(p.work / 'older.assembly.json')
        panel.save_recipe_as_button.click()
        settle()
        total = build('older.grim')
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(p.work, folder, ignore=shutil.ignore_patterns('home'))
        np.save(folder / 'total.npy', total)
        print('made', total.shape, 'peak', np.abs(total).max(), 'version', json.loads((folder / 'older.assembly.json').read_text())['version'])
        body = BODY[[1, 4, 12, 23]]
        print('the parts add', f'{np.abs(total - body).max() / np.abs(body).max():.2f} of the body')
else:
    with p.step('open'):
        for file in folder.iterdir():
            if file.is_file():
                shutil.copy(file, p.work / file.name)
        (p.work / 'older.grim').unlink()
        open_recipe('older.assembly.json')
        print('status:', panel.status_label.text(), '| next:', panel.next_step_label.text())
        print('parts:', [(part.kind, part.label, part.placed, part.response, part.problem) for part in panel.vehicle_parts()])
        total, before = build('again.grim'), np.load(folder / 'total.npy')
        print(f'opened and built: off by {np.abs(total - before).max() / np.abs(before).max():.1e} of the peak')
        p.files.append(p.work / 'saved.assembly.json')
        panel.save_recipe_as_button.click()
        settle()
        print('saved again as version', json.loads((p.work / 'saved.assembly.json').read_text())['version'])
        open_recipe('saved.assembly.json')
        print(f'once more: off by {np.abs(build("third.grim") - before).max() / np.abs(before).max():.1e} of the peak')
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
for told in p.dialogs[-5:]:
    print('dialog:', told[:200])
sys.stdout.flush()
from probe_kit import leave
leave(0)
