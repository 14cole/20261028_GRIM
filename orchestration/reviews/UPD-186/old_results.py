"""UPD-186: does a result count as that of the vehicle only while the vehicle's files are those that it was made from?

    PYTHONPATH=orchestration/checks python old_results.py CHECKOUT OUT FILES [PART ...]        AT_MOST=…

each       every file of the vehicle is saved again, one at a time, while GRIM's window and the Assembly tab stay in front, as when a
           run in another tab ends in the background; then Check placements and Save, Save alone, Save as, or a copy with files.
           Once right after a build, and once with a vehicle that was opened. And the same without a change.
typed      text that is still being typed in each field of the tab when GRIM is closed: the same as if the field had been left before
"""
import os
import sys
from pathlib import Path

mine_o = sys.argv[4:] or ['each']
sys.argv[4:] = ['none']
HERE_O = Path(__file__).resolve().parent
__file__ = str(HERE_O / 'folders.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_f in mine_f')[0], __file__, 'exec'), globals())
from GRIM_Backend.assembly.recipe import read_feature_assembly_recipe as read_o


def later_o(path):
    """The same file, saved again a second later."""
    when = path.stat().st_mtime_ns + 10 ** 9
    os.utime(path, ns=(when, when))


def saved_again_o(path):
    if path.suffix == '.grim':
        louder_f(path, 1.5)
    elif path.suffix == '.csv':
        path.write_bytes(path.read_bytes() + b'\n')
    else:
        later_o(path)


def current_o(vehicle):
    return read_o(vehicle).result_is_current


def each_o():
    place = rocket_170('each')
    vehicle = place / 'rocket_vehicle.assembly.json'
    say(build_186() and current_o(vehicle), f'built: {told_186()["bar"]}')
    kept = D / 'each kept'
    shutil_186.copytree(place, kept)
    files = {role: Path(path).name for role, path in panel.model.files_in_use()}
    own = {name for name in files.values() if (place / name).is_file()}
    print('   ', files)

    def back(state):
        """The folder as it was right after the first build, with the vehicle opened, or opened and built again."""
        for name in there_186(place):
            (place / name).unlink()
        shutil_186.copytree(kept, place, dirs_exist_ok=True)
        panel._recipe_dirty = False
        panel.load_recipe_path(vehicle); settle(); wait_160()
        if state == 'built':
            build_186('Yes')

    def check():
        panel.preview_button.click(); settle(); wait_160()

    def save():
        menu_186(panel.save_vehicle_action)
        return current_o(vehicle)

    def save_as():
        """Under another name, but with the same result."""
        output = panel.output_picker.path()
        menu_186(panel.save_vehicle_as_action, place / 'second')
        if panel.output_picker.path() != output:
            return None                     # it has a result of its own, which is not built yet
        return current_o(place / 'second.assembly.json')

    def copied():
        shutil_186.rmtree(D / 'each copy', ignore_errors=True)
        copy_f(D / 'each copy')
        held = (D / 'each copy/rocket_vehicle.grim').is_file()
        assert held == current_o(next((D / 'each copy').glob('*.json'))), 'the copy and its vehicle do not agree'
        return held

    ways = {'Save': save, 'Check placements, Save': lambda: (check(), save())[1], 'Save as': save_as, 'copy': copied,
            'Check placements, copy': lambda: (check(), copied())[1]}
    if not hasattr(panel, 'save_copy_action'):
        ways = {way: act for way, act in ways.items() if 'copy' not in way}
    for state in ('built', 'opened'):
        for name in (None, *sorted(own)):
            found = {}
            for way, act in ways.items():
                back(state)
                before = bool(panel._result_files())
                if name:
                    time.sleep(.01)
                    saved_again_o(place / name)
                found[way] = act()
                assert before, f'{state}: the result is not taken as current before anything was changed'
            wanted = name is None or name.endswith('.csv')      # the points stay as they were read until they are read again
            say(all(value in (wanted, None) for value in found.values()),
                f'{state}, {name or "nothing"} saved again meanwhile: the result counts as current: {found}')
    # A part that is not used does not matter.
    for state in ('built', 'opened'):
        back(state)
        check_part('Inlet', False)
        build_186('Yes')
        louder_f(place / 'inlet.grim', 2.)
        check()
        say(save(), f'{state}, the file of a part that is not used was saved again: the result counts as current')
    panel._recipe_dirty = False


ALL_O = dict(each=each_o)
for part_o in mine_o:
    name_, _, number_ = part_o.partition('=')
    print(f'== {part_o}', flush=True)
    ALL_O[name_](*([int(number_)] if number_ else []))
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:900])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
