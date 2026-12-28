"""UPD-186: the real file windows of Windows, with the real keyboard: what GRIM makes of a name that a person types there.

    PYTHONPATH=orchestration/checks python file_windows.py CHECKOUT OUT FILES [hidden|shown]        PICTURES=folder

The other scripts answer in place of these windows. FILES as for vehicle_files.py. "hidden" and "shown": whether Windows hides the endings of files that it
knows, a setting of Explorer that this script changes. So it only runs on a GitHub runner, which is thrown away.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

if os.environ.get('GITHUB_ACTIONS') != 'true' or sys.platform != 'win32':
    sys.exit('Only for a Windows runner of GitHub: it types with the real keyboard and changes a setting of Explorer.')
import winreg

hidden = 'shown' not in sys.argv[4:]
with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced') as place_:
    try:
        before_ = winreg.QueryValueEx(place_, 'HideFileExt')[0]
    except OSError:
        before_ = None
    winreg.SetValueEx(place_, 'HideFileExt', 0, winreg.REG_DWORD, int(hidden))
print(f'the endings of known files are {"hidden" if hidden else "shown"} (the runner had {before_})', flush=True)
from PySide6.QtWidgets import QFileDialog
TRUE = {kind: getattr(QFileDialog, kind) for kind in ('getOpenFileName', 'getSaveFileName', 'getExistingDirectory')}
sys.argv[4:] = ['none']
CHECKS = Path(__file__).resolve().parents[2] / 'checks'
__file__ = str(Path(__file__).resolve().with_name('vehicle_files.py'))
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
number_ = 0
for each in ('Desktop', 'Documents', 'Downloads', 'Music', 'Pictures', 'Videos'):       # the probe's own home folder has none, and Windows misses them
    Path(os.environ['USERPROFILE'], each).mkdir(parents=True, exist_ok=True)


def typed(press, title, text):
    """Press something in GRIM that opens a file window, and type into it. Returns what was seen there."""
    global number_
    number_ += 1
    told = D / f'typed_{number_}.txt'
    pictures = [str(pictures_186 / f'window_{number_}.png')] if pictures_186 else []
    person = subprocess.Popen([sys.executable, str(CHECKS / 'typist.py'), title, text, str(told), *pictures])
    end = time.time() + 30
    while time.time() < end and not told.exists():
        p.pump(); time.sleep(.05)
    in_front(window)
    asked_186.clear(); answers_186.clear()
    for kind, true in TRUE.items():
        setattr(QFileDialog, kind, true)
    press(); settle(); wait_160()
    person.wait(60)
    lines = told.read_text(encoding='utf-8').splitlines()
    print(f'    {title}: {" | ".join(lines[1:-1])}', flush=True)
    return lines


place = rocket_170('file windows')
ours = lambda: [name for name in there_186(place) if '.assembly' in name or name.endswith('.json')]
save_as, open_ = panel.save_vehicle_as_action.trigger, panel.open_vehicle_action.trigger
said = typed(save_as, 'Save the vehicle', 'study')
say(panel._recipe_path == place.resolve() / 'study.assembly.json', f'"study", typed as the window opens: {told_186()}, {ours()}')
said = typed(save_as, 'Save the vehicle', '^wing')
say(panel._recipe_path == place.resolve() / 'wing.assembly.json', f'"wing" in place of the whole name: {told_186()}, {ours()}')
said = typed(save_as, 'Save the vehicle', '^v1.2')
say(panel._recipe_path == place.resolve() / 'v1.2.assembly.json', f'"v1.2": {told_186()}, {ours()}')
said = typed(save_as, 'Save the vehicle', '^study')
asked = [line for line in said if line.startswith('asked')] + [each[2] for each in asked_186]
say(panel._recipe_path == place.resolve() / 'study.assembly.json' and len(asked) == 1, f'"study" once more, over the first one: {told_186()}, asked {asked}')
said = typed(save_as, 'Save the vehicle', '^other.json')
print(f'    "other.json": {told_186()}, {ours()}')
menu_186(panel.new_vehicle_action, answers=['Discard'])
said = typed(open_, 'Open a vehicle', str(place / 'wing.assembly.json'))
say(panel._recipe_path == place.resolve() / 'wing.assembly.json' and told_186()['bar'] == 'Ready to build.', f'opened: {told_186()}')
gone, vehicle, where = moved_186('file windows gone', 'elsewhere')
panel.load_recipe_path(vehicle); settle(); wait_160()
from GRIM_Backend.assembly.vehicle_ui import _short_names
said = typed(panel.find_files_button.click, f'Find {_short_names(panel.files_to_find())}', '^' + str(where))
say(not panel.files_to_find() and told_186()['bar'] == 'Ready to build.', f'Find files…: {told_186()}')
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
