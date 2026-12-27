"""UPD-127: a long FREDDY run ends, and its message comes up, while Plotting exports a sweep or Assembly builds.

    message_while_busy.py CHECKOUT

The progress windows of these two close and delete themselves. Is FREDDY's message still there then, and does GRIM go on?
Each case runs in a process of its own, because GRIM can end with it.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CASES = {'pictures': 'Plotting exports a sweep as pictures', 'animation': 'Plotting makes an animation of a sweep', 'build': 'Assembly builds'}


def case(which):
    sys.path[:0] = [str(tree), str(tree / 'tools' / 'GHOST'), str(HERE.parent / 'UPD-024_to_028')]
    import window as kit
    from PySide6.QtCore import Qt, QThread, QTimer
    from PySide6.QtWidgets import QMessageBox, QProgressDialog
    main, app = kit.open_window(), kit.app
    main._confirm_python_script_close = lambda *_: True
    tabs, names = main.main_tabs, [main.main_tabs.tabText(i) for i in range(main.main_tabs.count())]

    def show(name):
        tabs.setCurrentIndex(next(i for i, title in enumerate(names) if title.startswith(name)))
        kit.settle(main, 1.)
    show('FREDDY')
    gui = main.freddy_integration.workspace
    ends, ended, opened, closed = threading.Event(), [], [], []

    def finished(_result):
        sys.modules[type(gui).__module__].messagebox.showinfo('Material Mix', 'The search is done.')
        print('  the message was closed, and FREDDY went on', flush=True)
        ended.append(True)
    gui._run_background_task('Material Mix', lambda: ends.wait(60), finished, 'Material Mix Error')
    if which == 'build':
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
            parent = box.parentWidget()
            print(f"  FREDDY's message is there and belongs to {type(parent).__name__ + ' (' + parent.windowTitle() + ')' if parent else 'no window'}; "
                  f'the other job {"still runs" if busy() else "is done"}', flush=True)
        if opened and not busy() and not closed:
            closed.append(now)
        if opened and box is not None and (closed and now - closed[0] > 1.5 or now - opened[0] > 9.):
            print('  the other job is done, and the message is still there' if closed else '  the other job waits while the message is open', flush=True)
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
    os._exit(0 if ended and not busy() else 3)


if len(sys.argv) > 2 and sys.argv[2] in CASES:
    case(sys.argv[2])
folder = tempfile.mkdtemp()
runs = {}
for which in CASES:
    (Path(folder) / which).mkdir()
    runs[which] = subprocess.Popen([sys.executable, '-W', 'ignore', __file__, str(tree), which], cwd=Path(folder) / which, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8',
                                   errors='replace', env={**os.environ, 'WORK': str(Path(folder) / which), 'PYTHONUTF8': '1', 'QT_QPA_PLATFORM': os.environ.get('QT_QPA_PLATFORM', 'offscreen')})
bad = 0
for which, run in runs.items():
    out, err = run.communicate(timeout=200)
    print(('right ' if not run.returncode else 'WRONG ') + CASES[which])
    print(out.rstrip())
    if run.returncode:
        bad += 1
        lines = [line for line in err.strip().splitlines() if 'findfont' not in line and 'propagateSize' not in line]
        print(f'  GRIM ENDED with code {run.returncode} ({run.returncode & 0xffffffff:#x})\n   ', '\n    '.join(lines[:12] if 'Traceback' not in err else lines[-8:]))
print(f'{len(CASES) - bad} right, {bad} wrong', flush=True)
os._exit(0)
