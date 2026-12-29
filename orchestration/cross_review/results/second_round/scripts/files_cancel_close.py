"""A good build, then a change and a second build that is canceled at random moments, fails while the files are written, or is ended by closing the window.
The good files and the vehicle must stay together, byte for byte, or all be new."""
from files_kit import *
import files_kit as kit, random, builtins
panel, space = assembly(); kit.panel, kit.space = panel, space
rnd = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
place = vehicle('ex'); build(); out = panel.output_picker.path()
WATCH = ['rocket_vehicle.grim', 'rocket_parts.grim', 'rocket_vehicle.assembly.json', 'rocket_vehicle.assembly.points.csv', 'rocket_vehicle.assembly.lines.csv']
state = lambda: {n: sha(place / n) for n in WATCH}
good, first = state(), told()
print(first)
def quiet(): p.pump(lambda: not panel.job_is_running(), 60); settle()
on = True
for k in range(14):
    on = not on; check_part('seam', on); before = state()
    clear(); panel.build_button.click()
    moment = rnd.random() * 1.2; end = time.time() + moment
    while time.time() < end and panel.job_is_running(): QApplication.processEvents(); time.sleep(.002)
    kind = panel._active_kind; running = panel.job_is_running(); panel.request_cancel(); quiet()
    now = state(); same = [n for n in WATCH if now[n] == before[n]]
    print(f'cancel after {moment:.2f} s in {kind or "nothing"}: ', 'all as before' if len(same) == 5 else f'changed: {[n for n in WATCH if n not in same]}', '|', told()['title'], '|', told()['bar'][:60], '|', told()['below'][:80])
    if len(same) != 5 and 'Done' not in told()['bar']: print('   WRONG: half of the files are new')
    if len(same) == 5 and 'Done' in told()['bar']: print('   WRONG: says done')
# the files can't be written: each of them in turn is held by another program
import os as os_
really = os_.replace
for held in WATCH:
    on = not on; check_part('seam', on); before = state()
    def replace(a, b, **more):
        if pathlib.Path(b).name == held or pathlib.Path(a).name == held: raise PermissionError(13, 'The process cannot access the file because it is being used by another process', str(a), None, str(b))
        return really(a, b, **more)
    os_.replace = replace; opened = builtins.open
    def open_(file, mode='r', *a, **k):
        if isinstance(file, (str, os_.PathLike)) and pathlib.Path(file).name == held and set(mode) & set('wax+'): raise PermissionError(13, 'Permission denied', str(file))
        return opened(file, mode, *a, **k)
    builtins.open = open_; import io; io.open, was = open_, io.open
    try: build('Yes')
    finally: os_.replace, builtins.open, io.open = really, opened, was
    now = state(); changed = [n for n in WATCH if now[n] != before[n]]
    print(f'{held} is held: changed {changed} |', told()['title'], '|', told()['bar'][:80], '|', told()['below'][:200])
    build('Yes'); print('      free again:', told()['bar'][:60], told()['title'], [n for n in WATCH if state()[n] != before[n]])
# the window is closed during a build
on = not on; check_part('seam', on); before = state(); clear(); panel.build_button.click(); t = time.time()
while time.time() < t + .3: QApplication.processEvents()
print('close during', panel._active_kind, window.close(), window.isVisible(), window.status.currentMessage()); quiet(); now = state()
print('   files', 'as before' if now == before else [n for n in WATCH if now[n] != before[n]], told())
answers[:] = ['Cancel']; print('   closed again, answered Cancel:', window.close(), asked, window.isVisible()); clear(); answers[:] = ['Save']; print('   answered Save:', window.close(), asked, window.isVisible(), [n for n in WATCH if state()[n] != before[n]])
done()
