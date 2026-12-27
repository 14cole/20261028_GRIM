"""UPD-129: a vehicle that the version before saved gives the same field in the new one, in the window and on the command line.

    PYTHONPATH=orchestration/checks python older_vehicles.py CHECKOUT OUT make FOLDER [NAME…]     # in main
    PYTHONPATH=orchestration/checks python older_vehicles.py CHECKOUT OUT open FOLDER [NAME…]     # in the new version

Every vehicle is made in the window: a body file of one source, the nose azimuth that was entered or left blank, and parts:
copies at points, a line, a part in place, a gap around a round body. Opened in the new version it says what turn it keeps.
"""
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

what, folder = sys.argv[3], Path(sys.argv[4]).resolve()
mine = Path(__file__).resolve().parent / 'body_axes.py'
exec(compile(mine.read_text(encoding='utf-8').split("with step('a body from a SENTRi table')")[0], str(mine), 'exec'))
source = probe.read_text(encoding='utf-8')
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor

# name: body file, nose azimuth entered in the version before, parts; what the new version shows as the turn; what differs on purpose
VEHICLES = {
    'sentri_blank': ('sentri.grim', '', 'points line', '-90', ''),
    'sentri_90': ('sentri.grim', '90', 'points line', '0', ''),
    'sentri_0': ('sentri.grim', '0', 'points', '-90', ''),
    'sentri_450': ('sentri.grim', '-270', 'points', '0', ''),
    'sentri_blank_place': ('sentri.grim', '', 'place', '', ''),
    'sentri_90_place': ('sentri.grim', '90', 'points place', '0', ''),
    'sentri_blank_points_place': ('sentri.grim', '', 'points place', '-90', ''),
    'po_blank': ('po.grim', '', 'points line place', '', ''),
    'plain_blank': ('plain.grim', '', 'points line', '-90', ''),
    'plain_0': ('plain.grim', '0', 'line', '-90', ''),
    'plain_200': ('plain.grim', '200', 'points', '110', ''),
    'plain_blank_place': ('plain.grim', '', 'points place', '-90', 'part'),
    'ghost_blank': ('ghost.grim', '', 'points line', '', ''),
    'vehicle_blank': ('sentri_450_out.grim', '', 'line', '-90', ''),
    'vehicle_90': ('sentri_450_out.grim', '90', 'line', '0', ''),
    'round_blank': ('round.grim', '', 'gap', '', ''),
}
if len(sys.argv) > 5:
    VEHICLES = {name: VEHICLES[name] for name in sys.argv[5:]}
TUBE = [(0., .25), (.06, .17), (.06, -.2), (0., -.2)]
GROOVE = [*TUBE[:2], (.06, .03), (.05, .03), (.05, .0), (.06, .0), *TUBE[2:]]


def round_body(name, line):
    around, upward, nose = np.arange(0., 360., 20.), np.array([-15., 10., 30.]), dict(axis_az_deg=0., axis_el_deg=0., roll_deg=0.)
    drawing = dict(title='t', segment_count=1, ibcs=[], dielectrics=[], segments=[dict(name='s', seg_type=2, properties=[2, -12, 0, 0, 0],
                   point_pairs=[dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(line, line[1:])])])
    found = fields.bodies_from_bor_solver_result(solve_monostatic_rcs_bor(
        drawing, list(GHZ), fields.radar_grid_aspects(around, upward, 0., 0.).tolist(), geometry_units='meters', workers=2))
    fields.save_monostatic_grim(found, np.array(line), str(p.work / name), azimuths_deg=around, elevations_deg=upward, **nose)


def add_joint():
    """The bent line, from a CSV of its points and its 2-D file."""
    (p.work / 'joint.csv').write_text('line,x,y,z\n' + ''.join(','.join(['joint', *(repr(float(v)) for v in np.divide(at, INCH))]) + '\n' for at in JOINT))

    def answer(dialog):
        dialog.csv.set_path(str(p.work / 'joint.csv'))
        dialog.csv.editing_finished.emit()
        dialog.pickers['response'].set_path(str(p.work / 'seam.grim'))
        dialog.pickers['response'].editing_finished.emit()
        dialog.accept()
        return dialog.result()

    p.on_dialog['LineDialog'] = answer
    panel.add_part_actions['line'].trigger()
    settle()


def make(name):
    body, nose, parts, _shown, _differs = VEHICLES[name]
    panel.clear_all()
    settle()
    browse(panel.base_picker, body)
    if body != 'round.grim':
        browse(panel.surface_picker, 'body.stl')
        choose(panel.surface_units, 'meters')
    choose(panel.coordinate_units, 'inches')
    panel.nose_azimuth.setText(nose)
    panel.nose_azimuth.editingFinished.emit()
    settle()
    if 'points' in parts:
        for kind in ('ball', 'wire'):
            add_copies(kind, f'{kind}.grim', copy_rows(PLACES, kind))
    if 'line' in parts:
        add_joint()
    if 'place' in parts:
        panel.add_piece(str(p.work / 'small.grim'))
        settle()
    if 'gap' in parts:
        panel.add_ring(str(p.work / 'round_grooved.grim'), str(p.work / 'round.grim'))
        settle()
    holds = [(part.kind, part.label) for part in panel.vehicle_parts()]
    kinds = {'points': 'point', 'line': 'line', 'place': 'piece', 'gap': 'ring'}
    say(all(any(kind == kinds[each] for kind, _label in holds) for each in parts.split()), f'{name} holds {holds}')
    total = build(f'{name}_out.grim')
    p.files.append(p.work / f'{name}.assembly.json')
    panel.save_recipe_as_button.click()
    settle()
    np.save(p.work / f'{name}.npy', total)
    added = np.abs(total - field(body)).max() / np.abs(field(body)).max()
    print(f'made {name}: the parts add {added:.4f} of the body, recipe version', json.loads((p.work / f'{name}.assembly.json').read_text())['version'], flush=True)


def off_from(name, total):
    before = np.load(folder / f'{name}.npy')
    parts = np.abs(before - field(VEHICLES[name][0])).max()
    return np.abs(total - before).max() / parts


def on_the_command_line(name):
    run = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'GRIM_Backend.assembly.headless', '--quiet', 'run', str(p.work / f'{name}.assembly.json'), '--acknowledge-warnings'],
                         cwd=p.tree, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return run.returncode, run.stdout, run.stderr


if what == 'make':
    with step('files'):
        write_stl('body.stl', deck_body())
        point_file('ball.grim', 'ball'), point_file('wire.grim', 'wire'), seam_file('seam.grim')
        sentri('sentri.grim', SPOTS), sentri('small.grim', INLET)
        body_file('plain.grim', az=np.arange(0., 360., 10.), **GHOST_FIELD)
        body_file('ghost.grim', az=np.arange(0., 360., 10.), **{'assembly_angular_coordinate_contract': fields.ASSEMBLY_RADAR_ANGULAR_CONTRACT}, **GHOST_FIELD)
        said = RcsGrid.load(str(p.work / 'ghost.grim'))
        said.history = 'feature_sum radar-frame coherent axis_az=0 axis_el=0 roll=0'
        said.save(str(p.work / 'ghost.grim'))
        mesh_estimate.estimate_body_from_mesh(p.work / 'body.stl', output_grim=p.work / 'po.grim', units='meters', frequencies_ghz=list(GHZ),
                                              azimuths_deg=np.arange(0., 360., 10.), elevations_deg=[-20., 10., 35.])
        round_body('round.grim', TUBE), round_body('round_grooved.grim', GROOVE)
    for each in VEHICLES:
        with step(each):
            make(each)
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(p.work, folder, ignore=shutil.ignore_patterns('home'))
else:
    for file in folder.iterdir():
        if file.is_file() and not file.name.endswith('.npy'):
            shutil.copy(file, p.work / file.name)
    for name, (body, nose, parts, shown, differs) in VEHICLES.items():
        with step(name):
            told = len(p.dialogs)
            open_recipe(f'{name}.assembly.json')
            boxes, turn = [str(each) for each in list(p.dialogs)[told:] if 'Turned from mesh' in str(each)], panel.body_turn.text()
            say(turn == shown and bool(boxes) == (nose == '' and shown != ''), f'{name}: nose azimuth {nose or "blank"!r} became the turn {turn!r}, ' + ('with a message' if boxes else 'nothing is said'))
            total = build(f'{name}_window.grim')
            off = off_from(name, total)
            say(off < 1e-9 or bool(differs), f'{name}: built in the window, off by {off:.1e} of what the parts add' + (f' ({differs})' if differs and off >= 1e-9 else ''))
            for line in advice().splitlines():
                if any(word in line for word in ('turned', 'out of place', 'does not say how', 'same axes')):
                    print('        ', line[:300])
            p.files.append(p.work / 'again.assembly.json')
            panel.save_recipe_as_button.click()
            settle()
            told = len(p.dialogs)
            open_recipe('again.assembly.json')
            again = [str(each) for each in list(p.dialogs)[told:] if 'Turned from mesh' in str(each)]
            off = off_from(name, build(f'{name}_again.grim'))
            say(panel.body_turn.text() == turn and not again and (off < 1e-9 or bool(differs)), f'{name}: saved and opened once more, off by {off:.1e}')
    with step('on the command line'):
        for name in VEHICLES:
            if name != 'sentri_450':                    # the body of two others
                (p.work / f'{name}_out.grim').unlink()
        order = [name for name in VEHICLES if name != 'sentri_450']
        with ThreadPoolExecutor(3) as pool:
            ran = dict(zip(order, pool.map(on_the_command_line, order)))
        for name, (code, out, err) in ran.items():
            off = off_from(name, field(p.work / f'{name}_out.grim')) if (p.work / f'{name}_out.grim').is_file() else np.inf
            kept = VEHICLES[name][1] == '' and VEHICLES[name][3] != ''
            says = 'It keeps what it was built with' in out + err
            say(code == 0 and (off < 1e-9 or bool(VEHICLES[name][4])) and says == kept, f'{name}: ended with {code}, off by {off:.1e}, ' + ('says that it keeps the turn' if says else 'nothing is said about a turn'))
            if code:
                print('        ', (out + err)[-400:])

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print(bad, 'WRONG')
sys.stdout.flush()
from probe_kit import leave
leave(1 if bad or p.problems else 0)
