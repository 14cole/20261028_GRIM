"""The way GRIM runs a background job, in a tiny program without GRIM. Does the window freeze?

    python minimal.py KIND [SECONDS]

KIND    as_now         the job object deletes itself in its own thread, as on main
        at_thread_end  the same, when the thread ends (four places in the Assembly tab)
        in_window      the window drops the job object after the thread has ended
        in_pool        a job in Qt's thread pool, as the library search and the CEM tools use it
"""
import os
import subprocess
import sys
import time

KIND, SECONDS = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 30
if len(sys.argv) < 4:               # a frozen process can't report anything, so a second one watches it
    child = subprocess.Popen([sys.executable, __file__, KIND, str(SECONDS), 'child'], stdout=subprocess.PIPE, text=True)
    try:
        print(f'{KIND}: no freeze in {child.communicate(timeout=SECONDS + 15)[0].split()[-1]} jobs')
    except subprocess.TimeoutExpired:
        child.kill()
        print(f'{KIND}: FROZEN after about {(child.communicate()[0].split() or ["0"])[-1]} jobs')
    raise SystemExit

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6 import QtCore, QtWidgets

app = QtWidgets.QApplication([])


class Worker(QtCore.QObject):
    finished = QtCore.Signal(object)

    def run(self):
        self.finished.emit({})


class PoolJob(QtCore.QRunnable):
    def __init__(self):
        super().__init__()
        self.signals = Worker()

    def run(self):
        self.signals.finished.emit({})


class Window(QtCore.QObject):
    def __init__(self):
        super().__init__()
        self.view, self.jobs, self.end = QtWidgets.QPlainTextEdit(), 0, time.time() + SECONDS

    def start(self):
        self.jobs += 1
        if self.jobs % 10 == 0:
            print(self.jobs, flush=True)
        if KIND == 'in_pool':
            job = PoolJob()
            job.signals.finished.connect(self.publish)
            job.signals.finished.connect(self.over, QtCore.Qt.ConnectionType.QueuedConnection)
            QtCore.QThreadPool.globalInstance().start(job)
            return
        self.thread_, self.worker = QtCore.QThread(self), Worker()
        self.worker.moveToThread(self.thread_)
        self.worker.finished.connect(self.publish)
        self.thread_.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread_.quit)
        if KIND == 'as_now':
            self.worker.finished.connect(self.worker.deleteLater)
        elif KIND == 'at_thread_end':
            self.thread_.finished.connect(self.worker.deleteLater)
        self.thread_.finished.connect(self.thread_.deleteLater)
        self.thread_.finished.connect(self.over)
        self.thread_.start()

    def publish(self, payload):
        until = time.perf_counter() + .012          # GRIM takes about as long to show a result
        while time.perf_counter() < until:
            self.view.setPlainText('dataset_3 = dataset_1.coherent_add(dataset_2)\n' * 20)

    def over(self):
        self.thread_ = self.worker = None
        QtCore.QTimer.singleShot(0, self.start if time.time() < self.end else app.quit)


window = Window()
window.start()
app.exec()
print(window.jobs, flush=True)
os._exit(0)
