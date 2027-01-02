"""UPD-118: pictures of the new windows with a rocket: pictures.py TREE OUT FOLDER [WIDTH HEIGHT] (PYTHONPATH=orchestration/checks)"""
import sys
from pathlib import Path

folder, size = Path(sys.argv[3]), [int(a) for a in sys.argv[4:6]] or [1280, 720]
folder.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
probe = HERE.parents[1] / 'checks' / 'probes' / 'probe_assembly.py'
text = probe.read_text(encoding='utf-8')


def part(begin, end):
    exec(compile(text[text.index(begin):text.index(end)], str(probe), 'exec'), globals())


part('"""', '# --- features placed from CSV files')
part('# --- the Assembly tab', "with p.step('a vehicle built in the tab')")
sys.path.insert(0, str(HERE.parent / 'UPD-093'))
from rocket import rocket
from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh


def shot(widget, name):
    p.pump()
    widget.grab().save(str(folder / f'{name}_{size[0]}.png'))


with p.step('pictures'):
    window.resize(*size)
    mesh = np.concatenate(list(rocket(1.).values()))
    write_stl('rocket.stl', mesh)
    low, high = mesh.reshape(-1, 3).min(0), mesh.reshape(-1, 3).max(0)
    print('rocket from', low.round(3), 'to', high.round(3))
    az, el = np.arange(0., 360., 30.), np.array([0., 20.])
    estimate_body_from_mesh(p.work / 'rocket.stl', units='meters', output_grim=p.work / 'rocket.grim', frequencies_ghz=list(GHZ[:1]),
                            azimuths_deg=az, elevations_deg=el)
    near_axis = np.hypot(mesh[..., 0], mesh[..., 2]).max(axis=1)
    level = .5 * (low[1] + high[1])
    ring = mesh.reshape(-1, 3)
    radius = np.median(np.hypot(ring[:, 0], ring[:, 2])[np.abs(ring[:, 1] - level) < .1 * (high[1] - low[1])]) if np.any(np.abs(ring[:, 1] - level) < .1 * (high[1] - low[1])) else near_axis.min()
    print('radius', radius, 'level', level)
    panel.clear_all()
    settle()
    browse(panel.base_picker, 'rocket.grim')
    if not panel.surface_picker.path():
        browse(panel.surface_picker, 'rocket.stl')
    choose(panel.surface_units, 'meters')
    choose(panel.coordinate_units, 'inches')
    turn = np.radians([20, 50, 80])
    r, y1, y2 = radius / INCH, level / INCH, (level + .06 * (high[1] - low[1])) / INCH
    door = [(r * np.sin(turn[0]), y1, r * np.cos(turn[0])), (r * np.sin(turn[2]), y1, r * np.cos(turn[2])),
            (r * np.sin(turn[2]), y2, r * np.cos(turn[2])), (r * np.sin(turn[0]), y2, r * np.cos(turn[0]))]
    (p.work / 'door.csv').write_text('x,y,z\n' + ''.join(','.join(f'{v:.4f}' for v in at) + '\n' for at in [*door, door[0]]))
    (p.work / 'floating.csv').write_text('line,x,y,z\n' + ''.join(f'seam {i + 1},' + ','.join(f'{v:.4f}' for v in np.multiply(at, (1.1, 1, 1.1))) + '\n' for i in range(2) for at in door[2 * i:2 * i + 2]))

    def ask(file, name):
        def answer(dialog):
            dialog.csv.set_path(str(p.work / file))
            dialog.csv.editing_finished.emit()
            dialog.pickers['response'].set_path(str(p.work / 'seam.grim'))
            dialog.pickers['response'].editing_finished.emit()
            p.pump()
            shot(dialog, name)
            print(name, '|', dialog.check.text(), '|', dialog.size().toTuple())
            dialog.accept()
            if dialog.problem.isVisible():
                print('   problem:', dialog.problem.text())
            return dialog.result()

        p.on_dialog['LineDialog'] = answer
        panel.add_part_actions['line'].trigger()
        settle()

    shot(window, 'body')
    ask('door.csv', 'dialog_door')
    p.pump(lambda: panel._thread is None, timeout=20)
    shot(window, 'door')
    print('next:', panel.next_step_label.text())
    ask('floating.csv', 'dialog_floating')
    settle()
    shot(window, 'floating')
    print('next:', panel.next_step_label.text())
    body = RcsGrid.load(str(p.work / 'rocket.grim'))
    added = RcsGrid(az, el, GHZ[:1], ['VV', 'HH', 'VH'], rcs=.1 * np.asarray(body.rcs)[:, :, :1], units=SIGMA_3D,
                    extra={**GHOST_FIELD, 'coherent_sample_qa_json': json.dumps({'operation': 'coherent-subtract'})})
    added.save(p.work / 'inlet.grim')
    p.files.append([p.work / 'inlet.grim'])
    panel.add_part_actions['piece'].trigger()
    settle()
    shot(window, 'piece')
    print('next:', panel.next_step_label.text(), '| status:', panel.status_label.text())
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    print('parts:', [(q.kind, q.label, q.placed, q.response, q.problem) for q in panel.vehicle_parts()])

with p.step('PO Solver'):
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'PO' in tabs.tabText(i)))
    p.pump()
    page = window.po_solver.workspace
    sys.path.insert(1, str(Path(__file__).resolve().parents[2] / 'checks'))
    from po_method import with_boxes
    with_boxes(page)             # the "Method" list, since UPD-283
    page.mesh.set_path(str(p.work / 'rocket.stl'))
    page.mesh.editing_finished.emit()
    p.pump(lambda: page._survey is not None and page._survey.blocks is not None and 'body' in page.canvas.model.group_ids, timeout=60, what='the mesh')
    page.units.setCurrentIndex(page.units.findData('meters'))
    p.pump(lambda: page._survey.round_body is not None, timeout=30, what='the round body')
    page.round_body.setChecked(True)
    p.pump()
    shot(window, 'po')
    print('name', page.output.path(), '| looks:', page.round_body.isEnabled(), page.round_body.toolTip())
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-700:])
for told in p.dialogs[-5:]:
    print('dialog:', told[:200])
sys.stdout.flush()
from probe_kit import leave
leave(0)
