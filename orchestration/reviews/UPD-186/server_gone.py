"""The files of a vehicle lie on a server that can't be reached now, such as with a laptop away from the office: how long does GRIM hold still?

    PYTHONPATH=orchestration/checks python server_gone.py CHECKOUT OUT FILES        works with every version of the Assembly tab

FILES as for vehicle_files.py. The vehicle itself is on this PC. On Windows the server is an address that nobody has, and the seconds are measured. On Linux
each question to the drive is counted, as each of them waits on Windows until it gives up (about 20 s).
"""
import json
import os
import sys
import time
from pathlib import Path

sys.argv[4:] = ['none']
source = Path(__file__).resolve().parents[1] / 'UPD-170' / 'held_files.py'
__file__ = str(source)
exec(compile(source.read_text(encoding='utf-8').split('\nALL_170 = ')[0], str(source), 'exec'), globals())
SERVER = r'\\192.0.2.9\share' if REAL else '/offline/share'
asked = []
if not REAL:
    def count_calls(owner, name):
        real = getattr(owner, name)

        def call(path, *rest, **more):
            if isinstance(path, (str, os.PathLike)) and os.fspath(path).startswith('/offline'):
                asked.append(f'{name} {os.path.basename(os.fspath(path))}')
            return real(path, *rest, **more)
        setattr(owner, name, call)

    count_calls(os, "stat"); count_calls(os.path, "realpath")


def measured(what, do):
    asked.clear()
    began = time.time()
    try:
        do(); settle(); wait_160()
    except Exception as error:                      # such as a file that is not found, or my own limit after a long wait
        print(f'    {type(error).__name__}: {error}')
    print(f'    {what}: ' + (f'{time.time() - began:.0f} s' if REAL else f'{len(asked)} questions to the drive'), flush=True)


if REAL:                                            # does Windows remember that a server does not answer?
    times = []
    for number in range(8):
        began = time.time()
        os.path.exists(rf'{SERVER}\file {number}.grim')
        times.append(round(time.time() - began, 1))
    print('eight questions about files on that server, one after the other, took', times, 's', flush=True)
place = rocket_170('server')
panel.save_recipe_path(place / 'here.assembly.json')
data = json.loads((place / 'here.assembly.json').read_text(encoding='utf-8'))
there = lambda path: str(Path(SERVER) / Path(path).name) if path else path
values = data['values']
values['base_grim'], values['surface_mesh'] = there(values['base_grim']), there(values['surface_mesh'])
for key in ('point_datasets', 'line_datasets'):
    values[key] = {name: there(path) for name, path in values[key].items()}
values['pieces'] = [{**piece, 'response': there(piece['response'])} for piece in values['pieces']]
for key in ('point_sources', 'line_sources'):
    values[key] = {name: {**each, 'path': there(each['path'])} for name, each in values[key].items()}
data['source_manifest'] = [{**record, 'path': there(record['path'])} if 'locations_csv' not in record['role'] else record for record in data['source_manifest']]
(place / 'away.assembly.json').write_text(json.dumps(data), encoding='utf-8')
panel._recipe_dirty = False
print(f'{len(values["pieces"]) + len(values["point_datasets"]) + len(values["line_datasets"]) + 2} files on {SERVER}')
measured('the vehicle is opened', lambda: panel.load_recipe_path(place / 'away.assembly.json'))
print('    ', panel.next_step_label.text(), '|', panel.status_label.text()[:150])
measured('back in the window from another program', activate)
rows = [panel.parts_table.item(row, 0) for row in range(panel.parts_table.rowCount())]
measured('another part is chosen', lambda: panel.show_part('line', next(part.name for part in panel.vehicle_parts() if part.kind == 'line')))
if hasattr(panel, 'find_files_button'):
    p.files.append(None)
    measured('a click on Find files…, until its window opens', panel.find_files_button.click)
    p.files.clear()
    measured('the File menu', lambda: panel.file_button.menu().aboutToShow.emit())



def another_tab():
    """Another tab of the window, and back."""
    here = window.main_tabs.currentIndex()
    window.main_tabs.setCurrentIndex(0); settle(); asked.clear()
    window.main_tabs.setCurrentIndex(here)


measured('another tab, and back to this one', another_tab)
if hasattr(panel, 'save_vehicle_action'):
    measured('Save', lambda: panel.save_vehicle_action.trigger())
else:
    measured('Save', lambda: panel.save_recipe_path(panel._recipe_path))
print('    ', panel.status_label.text()[:150])
if hasattr(panel, 'save_copy_action'):
    p.files.append(str(place / 'a copy'))
    measured('Save copy with files…', lambda: panel.save_copy_action.trigger())
    p.files.clear()
    print('    ', panel.status_label.text()[:150])
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
panel._recipe_dirty = False
window._confirm_python_script_close = lambda *_: True
leave(0)
