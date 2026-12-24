"""A dataset job and a report export, each started after the last thread has ended but before the window has cleared it away."""
import os
import threading
import time
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.reports import workspace
from GRIM_Backend.ui.app import GrimCutWindow
app = QApplication([])
w = GrimCutWindow(settings=QSettings(os.path.join(os.environ['WORK'], 'g.ini'), QSettings.IniFormat))


def handle_events(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(.005)


results, begun = [], threading.Event()


def slow(*_, **__):
    begun.set()
    time.sleep(1.)
    return 'second'


def ended(thread):
    thread.quit()
    thread.wait(5000)


print('Datasets')
w._start_background_callable('first', lambda: 'first', results.append)
ended(w._background_worker_thread)
started = w._start_background_callable('second', slow, results.append)
begun.wait(3 if started else 0)
handle_events(2.)
print(f'   second job started: {started}. Results: {results}. Right: refused, or both results')

print('Reports')
ppt, results = w.ppt_workspace, []
ppt._start_export(workspace._ExportWorker(lambda *_, **__: 'first', None, 'x', None, {}), 'export', '', results.append)
ended(ppt._thread)
if ppt.job_is_running():
    print('   second export refused, right')
else:
    begun.clear()
    ppt._start_export(workspace._ExportWorker(slow, None, 'x', None, {}), 'export', '', results.append)
    begun.wait(3)
    handle_events(.2)
    print(f'   second export started. While it runs it is counted as running: {ppt.job_is_running()}. Right: True, or refused')
    handle_events(1.5)
os._exit(0)
