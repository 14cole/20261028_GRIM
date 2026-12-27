"""UPD-127: a long FREDDY run ends, and its message comes up, at a bad moment.

    message_while_busy.py CHECKOUT

pictures, animation, build: Plotting exports a sweep or Assembly builds. Their progress windows close and delete themselves.
minimized: the user has minimized GRIM meanwhile.
Is FREDDY's message still there then, can it be seen, and does GRIM go on? Each case runs in a process of its own, because GRIM can
end with it, and twice: with the code of the checkout, and with the correction that the review proposes. On Windows with real windows.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CASES = {'pictures': 'Plotting exports a sweep as pictures', 'animation': 'Plotting makes an animation of a sweep', 'build': 'Assembly builds', 'minimized': 'GRIM is minimized'}
CODES = {'own': 'the code of this version', 'proposed': 'the proposed correction'}


def proposed_parent(kw):
    from PySide6.QtWidgets import QApplication, QMainWindow
    if kw.get("parent"):
        return kw["parent"]
    window = QApplication.activeWindow()
    # A progress window closes by itself and would destroy the message with it.
    while window is not None and not isinstance(window, QMainWindow) and window.parentWidget() is not None:
        window = window.parentWidget().window()
    # No window is active if a long run ends while the user works in another program.
    return window or next((w for w in QApplication.topLevelWidgets()
                           if isinstance(w, QMainWindow) and w.isVisible()), None)


def case(which, code):
    sys.path[:0] = [str(tree), str(tree / 'tools' / 'GHOST'), str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
    import window as kit
    from probe_kit import leave
    from PySide6.QtCore import Qt, QThread, QTimer
    from PySide6.QtWidgets import QMessageBox, QProgressDialog
    main, app = kit.open_window(), kit.app
    main._confirm_python_script_close = lambda *_: True
    tabs, names = main.main_tabs, [main.main_tabs.tabText(i) for i in range(main.main_tabs.count())]
    native = app.platformName() == 'windows'
    main.activateWindow()

    def show(name):
        tabs.setCurrentIndex(next(i for i, title in enumerate(names) if title.startswith(name)))
        kit.settle(main, 1.)

    def photo(name):
        """The whole screen, on Windows only."""
        if native:
            from PySide6.QtCore import QBuffer
            import base64
            buffer = QBuffer()
            buffer.open(QBuffer.OpenModeFlag.WriteOnly)
            app.primaryScreen().grabWindow(0).scaledToWidth(700, Qt.SmoothTransformation).save(buffer, 'JPG', 80)
            text = base64.b64encode(bytes(buffer.data())).decode()
            print(f'PICTURE {which}_{code}_{name}.jpg\n' + '\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)

    def seen(widget):
        """What Windows says about a window."""
        if not native:
            return f'visible {widget.isVisible()}'
        import ctypes
        from ctypes import wintypes
        user, area = ctypes.windll.user32, wintypes.RECT()
        handle = ctypes.c_void_p(int(widget.winId()))
        user.GetWindowRect(handle, ctypes.byref(area))
        return f'shown {bool(user.IsWindowVisible(handle))}, minimized {bool(user.IsIconic(handle))}, at {area.left}, {area.top} to {area.right}, {area.bottom}'
    show('FREDDY')
    gui = main.freddy_integration.workspace
    module = sys.modules[type(gui).__module__]
    if code == 'proposed':
        type(module.messagebox)._parent = staticmethod(proposed_parent)
    ends, ended, opened, closed, restored = threading.Event(), [], [], [], []

    def finished(_result):
        module.messagebox.showinfo('Material Mix', 'The search is done.')
        print('  the message was closed, and FREDDY went on', flush=True)
        ended.append(True)
    gui._run_background_task('Material Mix', lambda: ends.wait(60), finished, 'Material Mix Error')
    if which == 'minimized':
        main.showMinimized()
        kit.settle(main, 1.)
        busy, moment = lambda: not restored, lambda: True
    elif which == 'build':
        from GRIM_Backend.assembly.tree import AssemblyTreePanel
        show('Assembly')
        panel, done = main.findChild(AssemblyTreePanel), []
        # The window that a build shows, closed by GRIM's own function for the end of a build.
        panel._build_dialog = QProgressDialog('Combining response grids…', 'Cancel', 0, 0, panel)
        panel._build_dialog.setWindowTitle('Build Assembly')
        panel._build_dialog.setWindowModality(Qt.WindowModal)
        panel._build_dialog.setMinimumDuration(0)
        panel._build_thread = QThread(panel)
        panel._build_dialog.show()
        QTimer.singleShot(4000, lambda: (panel._build_stopped(), done.append(True)))
        busy, moment = lambda: not done, lambda: True
    else:
        from GRIM_Backend.ui import sweep_export
        show('Plotting')
        kit.add(main, *kit.noise('one', 25))
        kit.choose_rows(main, 0)
        main.list_az.selectAll()
        kit.pick(main.list_freq, [0])
        kit.button(main, 'azimuth_rect').click()
        kit.settle(main, .3)
        kit.button(main, 'slider').click()
        main.plot_slider.combo_axis.setCurrentIndex(main.plot_slider.combo_axis.findData('frequency'))
        kit.settle(main, .3)
        main._refresh_plot_slider()
        # In place of FFmpeg a program that takes three seconds.
        sweep_export.gif_command = lambda *_: [sys.executable, '-c', 'import time; time.sleep(3)']
        job = sweep_export.SweepExporter(main, Path(tempfile.mkdtemp()) / 'sweep', kind='images' if which == 'pictures' else 'gif', seconds=.1, executable='none')
        job.start()
        busy, moment = lambda: not job.finished, lambda: which == 'pictures' or job.process is not None
    began = time.monotonic()

    def watch():
        now = time.monotonic()
        if now - began > .5 and moment():
            ends.set()                       # FREDDY's run ends while the other job goes on
        box = next((w for w in app.topLevelWidgets() if isinstance(w, QMessageBox) and w.isVisible() and w.windowTitle() == 'Material Mix'), None)
        if box is not None and not opened:
            opened.append(now)
            parent, active = box.parentWidget(), app.activeWindow()
            print(f"  FREDDY's message is there and belongs to {type(parent).__name__ + ' (' + parent.windowTitle() + ')' if parent else 'no window'}; "
                  f'the other job {"still runs" if busy() else "is done"}; active is {type(active).__name__ if active else "none"}', flush=True)
        if box is not None and opened and len(opened) == 1 and now - opened[0] > 1.2:
            opened.append(now)
            print(f'  after a second the message is {seen(box)}; GRIM is {seen(main)}', flush=True)
            photo('open')
            if which == 'minimized':
                main.showNormal()            # as a click in the taskbar does
                main.activateWindow()
                restored.append(now)
        if opened and not busy() and not closed:
            closed.append(now)
        if opened and box is not None and (closed and now - closed[0] > 1.5 or now - opened[0] > 9.):
            print(('  the other job is done, and the message is still there' if which != 'minimized' else '  GRIM is back') if closed else '  the other job waits while the message is open',
                  f'; the message is {seen(box)}', sep='', flush=True)
            photo('later')
            timer.stop()
            box.accept()
    timer = QTimer()
    timer.timeout.connect(watch)
    timer.start(50)
    while time.monotonic() - began < 60 and not (ended and not busy()):
        app.processEvents()
        time.sleep(.004)
    kit.settle(main, .5)
    print('  GRIM goes on' if ended and not busy() else '  the message or the other job did not come to its end', flush=True)
    leave(0 if ended and not busy() else 3)        # os._exit alone can crash on Windows after everything went well


if len(sys.argv) > 3 and sys.argv[2] in CASES:
    case(sys.argv[2], sys.argv[3])
real = 'windows' if sys.platform == 'win32' else 'offscreen'
folder, bad = tempfile.mkdtemp(), 0
new = '_parent' in (tree / 'tools' / 'FREDDY' / 'ibc' / 'ui_controls.py').read_text(encoding='utf-8')
for code in CODES if new else ('own',):
    print(f'== {CODES[code]}', flush=True)
    for which in CASES:                              # one after the other: only one window can be the active one
        there = Path(folder) / f'{which}_{code}'
        there.mkdir()
        run = subprocess.run([sys.executable, '-W', 'ignore', __file__, str(tree), which, code], cwd=there, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=150,
                             env={**os.environ, 'WORK': str(there), 'PYTHONUTF8': '1', 'QT_QPA_PLATFORM': os.environ.get('PLATFORM', real)})
        print(('right ' if not run.returncode else 'WRONG ') + CASES[which])
        print(run.stdout.rstrip(), flush=True)
        if run.returncode:
            bad += 1
            lines = [line for line in run.stderr.strip().splitlines() if 'findfont' not in line and 'propagateSize' not in line]
            print(f'  GRIM ENDED with code {run.returncode} ({run.returncode & 0xffffffff:#x})\n   ', '\n    '.join(lines[:12] if 'Traceback' not in run.stderr else lines[-8:]), flush=True)
print(f'{bad} wrong', flush=True)
os._exit(0)
