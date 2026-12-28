"""UPD-186: the real file windows of Windows, with the real keyboard: what GRIM makes of a name that a person types there.

    PYTHONPATH=orchestration/checks python file_windows.py CHECKOUT OUT FILES [hidden|shown] [save] [copy]        PICTURES=folder

The other scripts answer in place of these windows. FILES as for vehicle_files.py. "hidden" and "shown": whether Windows hides the endings of files that it
knows, a setting of Explorer that this script changes. So it only runs on a GitHub runner, which is thrown away. "save": Save as…, Open… and Find files…,
which is what it does without a word; "copy": Save copy with files….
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
wanted_w = [each for each in sys.argv[4:] if each in ('save', 'copy')] or ['save']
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


def typed(press, title, text, just_before=lambda: None):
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
    just_before()
    press(); settle(); wait_160()
    person.wait(60)
    lines = told.read_text(encoding='utf-8').splitlines()
    print(f'    {title}: {" | ".join(lines[1:-1])}', flush=True)
    return lines


if 'save' in wanted_w:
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
if 'copy' in wanted_w:
    place = rocket_170('file windows copy')
    vehicle = panel.save_recipe_path(place / 'rocket.v2.assembly.json')
    ALL_FILES = ['Body/rocket.grim', 'Body/rocket.stl', 'Parts/inlet.grim', 'Parts/joint.csv', 'Parts/joint.grim', 'Parts/latch.grim', 'Parts/latches.csv',
                 'rocket.v2.assembly.json', 'rocket.v2.assembly.lines.csv', 'rocket.v2.assembly.points.csv']
    copy_, title_ = panel.save_copy_action.trigger, 'Name a new folder for the copy'
    said = typed(copy_, title_, '=')
    say(there_186(place / 'rocket.v2 files') == ALL_FILES if (place / 'rocket.v2 files').is_dir() else False, f'the name that GRIM proposes: {told_186()["below"]!r}, folders {sorted(each.name for each in place.iterdir() if each.is_dir())}')
    say(panel._recipe_path == vehicle, f'the first vehicle stays open: {told_186()["title"]!r}')
    # Once more: the folder that GRIM named first is there now.
    said = typed(copy_, title_, '=')
    held = said[1].split("'")[1] if len(said) > 1 and "'" in said[1] else ''
    say(held not in ('', 'rocket.v2 files') and (place / held).is_dir() and there_186(place / held) == ALL_FILES, f'the name that GRIM proposes then: {held!r}, {told_186()["below"]!r}, folders {sorted(each.name for each in place.iterdir() if each.is_dir())}')
    said = typed(copy_, title_, '^for the archive 1.5')
    made = next(place.rglob('for the archive 1.5'), None)
    say(made is not None and made.parent == place and there_186(made) == ALL_FILES, f'"for the archive 1.5": {told_186()["below"]!r}, it is in {made and made.parent.name!r}')
    said = typed(copy_, title_, '^joint.csv')
    say((place / 'joint.csv').is_file() and (made is None or made.parent != place or 'exists already' in told_186()['below']), f'the name of a file that is there: {told_186()["below"]!r}, still a file {(place / "joint.csv").is_file()}')
    # A part is solved again while GRIM is in front, and the copy is the next click. The file window comes between.
    panel.output_picker.set_path(str(place / 'built.grim')); panel._output_path_changed(); settle()
    say(build_186('Yes', 'Yes'), f'built: {told_186()["bar"]}')

    def solved_again():
        held = dict(np.load(place / 'inlet.grim', allow_pickle=False))
        held['rcs_complex'] = held['rcs_complex'] * 2.
        time.sleep(.05)
        with open(place / 'inlet.grim', 'wb') as file:
            np.savez(file, **held)
    said = typed(copy_, title_, '^solved again', solved_again)
    made = next(place.rglob('solved again'), None)
    names_ = there_186(made) if made else []
    say('built.grim' not in names_ and names_, f'a part was solved again just before: the result from before is in the copy: {"built.grim" in names_}; {told_186()["below"]!r}')
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
