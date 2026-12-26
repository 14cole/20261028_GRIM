"""Does Windows Explorer delete files that are dropped on GRIM while Shift is held down? Only for Windows.

    python explorer_drop.py CHECKOUT

A real Explorer window stands on the left and GRIM on the right, and real mouse and key events drag files from one to the other, without and with Shift.
Afterwards: was the file taken, and is it still in its folder? Two plain windows come first: one accepts the action that is proposed, as GRIM does, the
other always answers "copy". All files are copies in a folder of this script.
"""
import base64
import ctypes
import faulthandler
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
if os.name != 'nt':
    sys.exit('only for Windows')
faulthandler.dump_traceback_later(600, exit=True)               # says where it hangs
subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-DisplayResolution -Width 1920 -Height 1080 -Force'], capture_output=True)
os.environ.update(QT_QPA_PLATFORM='windows', WORK=tempfile.mkdtemp())
sys.path[1:1] = [str(tree), str(tree / 'tools/GHOST'), str(HERE.parent / 'UPD-024_to_028')]
sys.path.append(str(tree / 'tools/FREDDY'))
os.chdir(tree / 'tools/GHOST')
import numpy as np
from PySide6.QtCore import QBuffer, QByteArray, QPoint, Qt, QTimer
from PySide6.QtWidgets import QWidget
from window import app, open_window, settle
from GRIM_Backend.datasets.grid import RcsGrid
from ibc.converter_dialog import FileConverterDialog
from ibc.material_explorer import MaterialExplorerWidget
from tests.test_assembly_features import box, write_stl

user32, shell32 = ctypes.WinDLL('user32'), ctypes.WinDLL('shell32')
for name, kinds in dict(SetWindowPos=[ctypes.c_void_p, ctypes.c_void_p, *[ctypes.c_int] * 4, ctypes.c_uint], GetClassNameW=[ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int],
                        GetWindowTextW=[ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int], PostMessageW=[ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p],
                        SetForegroundWindow=[ctypes.c_void_p]).items():
    getattr(user32, name).argtypes = kinds
print('screen:', user32.GetSystemMetrics(0), 'x', user32.GetSystemMetrics(1), '| Windows', sys.getwindowsversion().build, flush=True)

folder = Path(tempfile.mkdtemp(prefix='dropped_from_')) / 'files for GRIM'; folder.mkdir()
SETS = 'plain', 'plain_shift', 'open_shift', 'plain_range1', 'plain_range2', 'copy_shift', 'network', 'network_shift', 'table', 'table_shift', 'plot_shift', 'assembly', 'assembly_shift', 'po_shift', 'range1', 'range2', 'range3', 'converter_shift', 'materials_shift'
angles = np.arange(0., 360., 30.)
for one in SETS:
    if one.startswith(('table', 'plot', 'range')):
        RcsGrid(angles, [0.], [3.], ['VV'], rcs=np.full((12, 1, 1, 1), 1. + 0j), units=dict(azimuth='deg', elevation='deg', frequency='GHz')).save(str(folder / f'{one}.grim'))
    elif one.startswith(('converter', 'materials')):
        (folder / f'{one}.csv').write_text('frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n8,3,-0.1,1,0\n9,3,-0.1,1,0\n')
    else:
        write_stl(folder / f'{one}.stl', box((.4, 1., .2)))
where = {path.stem: path for path in folder.iterdir()}
shutil.copytree(folder, Path(os.environ['WORK']) / 'kept')


class Bin(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint), ('size', ctypes.c_longlong), ('items', ctypes.c_longlong)]


def in_the_bin():
    info = Bin(ctypes.sizeof(Bin)); shell32.SHQueryRecycleBinW(None, ctypes.byref(info)); return info.items


class Takes(QWidget):
    """Accepts what is proposed, as every tab of GRIM does."""

    said = ''

    def dragEnterEvent(self, event): self.answer(event)
    def dragMoveEvent(self, event): self.answer(event)

    def dropEvent(self, event):
        self.said = f'proposed {event.proposedAction().name}, {len(event.mimeData().urls())} files'; self.answer(event); self.said += f', answered {event.dropAction().name}'

    def answer(self, event): event.acceptProposedAction()


class Copies(Takes):
    """Always answers "copy"."""

    def answer(self, event): event.setDropAction(Qt.DropAction.CopyAction); event.accept()


class Holds(Takes):
    """Accepts what is proposed and has the files open for six more seconds, as a program does that still reads them."""

    def dropEvent(self, event):
        files = [open(url.toLocalFile(), 'rb') for url in event.mimeData().urls()]; super().dropEvent(event)
        QTimer.singleShot(6000, lambda: [file.close() for file in files])


def explorer_window(path):
    subprocess.Popen(['explorer.exe', str(path)])
    for _ in range(150):
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def each(handle, _more):
            text = ctypes.create_unicode_buffer(300); user32.GetClassNameW(handle, text, 300)
            if text.value == 'CabinetWClass':
                user32.GetWindowTextW(handle, text, 300)
                if folder.name in text.value:
                    found.append(handle)
            return True
        user32.EnumWindows(each, None)
        if found:
            time.sleep(2.); user32.SetWindowPos(found[0], -1, 0, 0, 905, 1000, 0x40); user32.SetForegroundWindow(found[0]); time.sleep(1.5); return found[0]
        time.sleep(.2)
    raise RuntimeError('no Explorer window')


ASK = r'''
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$w = $A::FromHandle([IntPtr]%d)
$c = New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::ListItem)
foreach ($i in $w.FindAll('Descendants', $c)) { $r = $i.Current.BoundingRectangle; '{0}|{1:F0}|{2:F0}|{3:F0}|{4:F0}' -f $i.Current.Name, $r.X, $r.Y, $r.Width, $r.Height }
'''


def items(handle):
    """Where each file stands in the Explorer window."""
    for _ in range(12):
        run = subprocess.run(['powershell', '-NoProfile', '-Command', ASK % handle], capture_output=True, text=True, errors='replace')
        found = {}
        for line in run.stdout.splitlines():
            if line.count('|') == 4:
                name, x, y, w, h = line.split('|'); found[Path(name).stem] = int(float(x)) + min(40, int(float(w)) // 2), int(float(y)) + int(float(h)) // 2
        if found:
            return found
        time.sleep(.5)
    raise RuntimeError('no files in the Explorer window: ' + (run.stdout + run.stderr)[:600])


def move(a, b, steps=20):
    for step in range(1, steps + 1):
        user32.SetCursorPos(a[0] + (b[0] - a[0]) * step // steps, a[1] + (b[1] - a[1]) * step // steps); user32.mouse_event(1, 0, 0, 0, 0); time.sleep(.03)


def key(down): user32.keybd_event(0x10, 0, 0 if down else 2, 0); time.sleep(.15)


def drag(start, target, shift, first=None):
    """From an item to a place, Shift held from the first move on, or from the selection of a range on."""
    if first:                                                  # click the first file, hold Shift, take the last one
        user32.SetCursorPos(*first); time.sleep(.2); user32.mouse_event(2, 0, 0, 0, 0); time.sleep(.05); user32.mouse_event(4, 0, 0, 0, 0); time.sleep(.6); key(True)
    user32.SetCursorPos(*start); time.sleep(.3); user32.mouse_event(2, 0, 0, 0, 0); time.sleep(.25)
    close = start[0] + 24, start[1] + 10; move(start, close, 6)
    if shift and not first:
        key(True)
    move(close, target); time.sleep(.6); user32.mouse_event(4, 0, 0, 0, 0); time.sleep(.6)
    if shift:
        key(False)
    time.sleep(2.)


failures, result, wanted, pictures = [], [], {}, []


def picture(told):
    show(lambda: pictures.append((told, app.primaryScreen().grabWindow(0).toImage().scaledToWidth(1100, Qt.TransformationMode.SmoothTransformation))))


def aim(widget, x=.5, y=.5):
    """A place on the screen, asked for in the thread of the window."""
    wanted['widget'], wanted['at'], wanted['point'] = widget, (x, y), None
    while wanted['point'] is None:
        time.sleep(.02)
    return wanted['point']


def show(call):
    wanted['call'] = call
    while 'call' in wanted:
        time.sleep(.02)
    time.sleep(1.)


def work():
    try:
        real = folder.resolve(); share = Path(f'//localhost/{real.drive[0]}$') / real.relative_to(real.anchor)
        handle = explorer_window(share)                         # first the same folder by way of the network: there is no recycle bin for it
        print('by the network:', share.is_dir(), sorted(items(handle))[:3], flush=True)

        def one(names, place, shift, told, first=None):
            takes.said = copies.said = holds.said = 'did not arrive'; places, before = items(handle), in_the_bin()
            drag(places[names[-1]], aim(*place), shift, places[names[0]] if first else None)
            left = [name for name in names if where[name].exists()]
            print(f"{'gone ' if len(left) < len(names) else 'there'} {', '.join(names):26} {'with Shift' if shift else 'no key    '} on {told:34} still in the folder: {len(left)} of {len(names)}"
                  f" | in the recycle bin: {in_the_bin() - before} more | {state()}", flush=True)
            result.append((names, len(left)))
            if state() == 'did not arrive':
                raise RuntimeError('the drop did not arrive')

        state = lambda: takes.said
        one(['network'], (takes,), False, 'a window that accepts the proposal')
        one(['network_shift'], (takes,), True, 'a window that accepts the proposal'); picture('after the drop from the network')
        user32.PostMessageW(handle, 0x10, None, None); time.sleep(1.5); handle = explorer_window(folder)
        print('files in Explorer:', sorted(items(handle)), flush=True)
        one(['plain'], (takes,), False, 'a window that accepts the proposal')
        one(['plain_shift'], (takes,), True, 'a window that accepts the proposal')
        one(['plain_range1', 'plain_range2'], (takes,), True, 'the same, range chosen with Shift', first=True)
        state = lambda: copies.said
        one(['copy_shift'], (copies,), True, 'a window that answers "copy"')
        show(lambda: (takes.hide(), copies.hide(), holds.hide(), window.show(), window.raise_()))
        state = lambda: f'datasets: {window.table.rowCount()}'
        one(['table'], (window.table.viewport(), .5, .7), False, "GRIM's list of datasets")
        one(['table_shift'], (window.table.viewport(), .5, .7), True, "GRIM's list of datasets")
        one(['plot_shift'], (window.plot_canvas,), True, "GRIM's plot")
        one(['range1', 'range2', 'range3'], (window.table.viewport(), .5, .7), True, 'the list, range chosen with Shift', first=True); picture('after the range on the list')
        show(lambda: open_tab('Assembly'))
        panel = window.feature_assembly_panel
        state = lambda: f"mesh: {Path(panel.surface_picker.path()).name or 'none'}"
        one(['assembly'], (window.assembly_workspace.scene_canvas,), False, "GRIM's Assembly tab")
        one(['assembly_shift'], (window.assembly_workspace.scene_canvas,), True, "GRIM's Assembly tab")
        show(lambda: open_tab('PO Solver'))
        page = window.po_solver.workspace
        state = lambda: f"mesh: {Path(page.mesh.path()).name or 'none'}, says: {page.error.text()[:120]}"
        one(['po_shift'], (page.canvas,), True, "GRIM's PO Solver tab")
        show(lambda: (window.hide(), converter.show(), converter.raise_()))
        state = lambda: f"file: {Path(converter.path_edit.text()).name or 'none'}"
        one(['converter_shift'], (converter,), True, "FREDDY's File Converter")
        show(lambda: (converter.hide(), materials.show(), materials.raise_()))
        state = lambda: f'materials: {len(materials.model.sources)}'
        one(['materials_shift'], (materials,), True, "FREDDY's Material Explorer"); picture('after the drop on the Material Explorer')
        show(lambda: (materials.hide(), holds.show(), holds.raise_()))      # last, as Explorer may open a window of its own
        state = lambda: holds.said
        one(['open_shift'], (holds,), True, 'a window that has the file still open'); picture('after a file that was still open')
        time.sleep(6.); print('      open_shift, after it was closed:', 'there' if where['open_shift'].exists() else 'gone', flush=True)
        user32.PostMessageW(handle, 0x10, None, None)
    except Exception:
        failures.append(traceback.format_exc())


def open_tab(name):
    window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith(name)))


takes, copies, holds = Takes(), Copies(), Holds()
for number, plain in enumerate((takes, copies, holds)):
    plain.setAcceptDrops(True); plain.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint); plain.setGeometry(930 + 500 * (number % 2), 100 + 460 * (number // 2), 460, 380); plain.show()
converter, materials = FileConverterDialog(), MaterialExplorerWidget()
for each in converter, materials:
    each.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint); each.setGeometry(930, 60, 900, 860)
window = open_window(1000, 960); window.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint); window.move(912, 0); window.hide()
thread = threading.Thread(target=work, daemon=True); thread.start()
while thread.is_alive():
    app.processEvents(); time.sleep(.004)
    if wanted.get('widget') is not None and wanted.get('point') is None:
        widget, (x, y) = wanted['widget'], wanted['at']; place = widget.mapToGlobal(QPoint(int(widget.width() * x), int(widget.height() * y))); wanted['point'] = place.x(), place.y()
    if 'call' in wanted:
        wanted['call'](); wanted.pop('call')
if failures:
    print('WRONG', failures[0][-900:]); pictures.append(('at the failure', app.primaryScreen().grabWindow(0).toImage().scaledToWidth(1100, Qt.TransformationMode.SmoothTransformation)))
for told, shot in pictures:
    data = QByteArray(); buffer = QBuffer(data); buffer.open(QBuffer.OpenModeFlag.WriteOnly); shot.save(buffer, 'JPG', 45)
    text = base64.b64encode(bytes(data)).decode(); print('PICTURE AT', told); print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)))
print('END'); sys.stdout.flush(); os._exit(0)
