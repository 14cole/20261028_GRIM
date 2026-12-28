"""UPD-159: vehicles that this version of GRIM does not read are refused in clear words, and the open vehicle stays as it was.

    PYTHONPATH=orchestration/checks python older_files.py CHECKOUT OUT FILES PICTURES

FILES is a folder that UPD-123/rocket_files.py has written.

Each file is opened with Open vehicle…, dropped on the tab, resumed as a draft, and built from the command line.
"""
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

HERE_159 = Path(__file__).resolve().parent
sys.argv[5:] = ['none']
__file__ = str(HERE_159.parent / 'UPD-142' / 'eyes.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
from PySide6.QtCore import QMimeData, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from GRIM_Backend.assembly.model import FEATURE_RECIPE_VERSION

tree_159 = Path(sys.argv[1]).resolve()
vehicle()
good = p.work / 'good.assembly.json'
panel.save_recipe_path(good)
payload = json.loads(good.read_text())
say(payload['version'] == FEATURE_RECIPE_VERSION == 13, f'a vehicle saved now has version {payload["version"]}')

cases = {}
for version in (1, 5, 7, 11, 12, 14, 13.0, '13', True, None):
    cases[f'version {version!r}'] = {**payload, 'version': version}
bare = {name: value for name, value in payload.items() if name != 'version'}
cases['no version'] = bare
for key in ('body_turn_deg', 'rings', 'pieces', 'line_sources', 'shadow'):
    values = {name: value for name, value in payload['values'].items() if name != key}
    cases[f'without {key}'] = {**payload, 'values': values}
checked = copy.deepcopy(payload)
checked['values']['point_response_settings'].setdefault('latch', {})['mirror'] = True
cases['mirror true, as before the axes'] = checked


def now():
    """The open vehicle: what would be saved, its list, and what is drawn."""
    return vehicle_text(), [(part.key, part.label, part.placed) for part in panel.vehicle_parts()], sorted(space.scene_model.group_ids)


def dropped(path):
    """On the 3-D view, as Windows would."""
    on = space.scene_canvas
    at, handle, data = QPointF(on.mapTo(window, on.rect().center())), window.windowHandle(), QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(path))])
    how = Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    enter, move = QDragEnterEvent(at.toPoint(), *how), QDragMoveEvent(at.toPoint(), *how)
    QApplication.sendEvent(handle, enter)
    assert enter.isAccepted(), 'the tab takes no such file'
    move.setDropAction(enter.dropAction())
    move.accept()                               # as it was for the event before
    QApplication.sendEvent(handle, move)
    assert move.isAccepted(), 'the tab takes no such file'
    QApplication.sendEvent(handle, QDropEvent(at, *how))


def opened(path):
    p.files.append(str(path))
    panel.load_recipe_button.click()


def resumed(path):
    p.files.append(str(path))
    panel._resume_draft()


panel.load_recipe_path(good)
settle()
before, environment = now(), {**os.environ, 'PYTHONPATH': os.pathsep.join(map(str, (tree_159, tree_159 / 'tools/GHOST')))}
said = {}
for name, content in cases.items():
    file = p.work / 'other.assembly.json'
    file.write_text(json.dumps(content))
    for way in (opened, dropped, resumed):
        panel.status_label.setText('nothing said')
        way(file)
        settle()
        text = panel.status_label.text()
        kept = now()
        said.setdefault(text, []).append((name, way.__name__))
        right = 'other.assembly.json' in text or 'missing value' in text or 'mirror must be' in text
        say(right and kept == before and not panel._recipe_dirty and panel._recipe_path == good.resolve(),
            f'{name}, {way.__name__}: ' + ('' if kept == before else 'THE OPEN VEHICLE HAS CHANGED: ' + str([a == b for a, b in zip(kept, before)]) + ' ') + repr(text[:200]))
    out = p.work / Path(content['values']['output_grim']).name
    run = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'GRIM_Backend.assembly.headless', 'run', str(file)], env=environment, cwd=p.work, capture_output=True, text=True)
    say(run.returncode != 0 and 'Traceback' not in run.stderr and not out.exists() and (run.stdout + run.stderr).strip() != '',
        f'{name}, command line: exit {run.returncode}, {(run.stdout + run.stderr).strip()[:200]!r}')
for text, ways in said.items():
    print(f'  {len(ways)} times: {text!r}')

# After all that the good one still opens and the vehicle can be built
opened(good)
settle()
say(now() == before, 'the vehicle of this version opens as before')
for problem in p.problems:
    say(False, f"{problem['where']}: {problem['error']}\n{problem['trace']}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
panel._recipe_dirty = False
window._confirm_python_script_close = lambda *_: True
leave(0)
