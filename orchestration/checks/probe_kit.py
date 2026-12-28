"""Shared pieces of the probes.

A probe is one script that imports the suite from a checkout, exercises one
area the way a user would, and records what came out:

    python probes/probe_plotting.py CHECKOUT OUTPUT_FOLDER

It writes <name>.npz (numbers) and <name>.json (texts, problems, timings).
compare.py sets the results of two checkouts side by side, so a probe must
record the same values on every run, and nothing tied to the clock, the machine
or a temporary folder.
"""
import collections
import contextlib
import faulthandler
import json
import logging
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import traceback
import warnings

for _name in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_name, '1')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.dont_write_bytecode = True

import numpy as np

QUIET_QT = ('propagateSizeHints',)


class Probe:
    """Collects results and problems. A problem makes the probe fail."""

    def __init__(self, name, paths=(), limit=240):
        self.name = name
        self.tree = pathlib.Path(sys.argv[1]).resolve()
        self.out = pathlib.Path(sys.argv[2]).resolve()
        self.out.mkdir(parents=True, exist_ok=True)
        self.work = pathlib.Path(tempfile.mkdtemp(prefix=f'probe-{name}-')).resolve()     # Windows may shorten it
        self.numbers, self.texts, self.checks = {}, {}, {}
        self.problems, self.dialogs, self.seconds = [], [], {}
        self.warned = set()
        self.jobs = {}                       # class of a job object -> what destroyed it
        self.files = collections.deque()     # answers for file dialogs, in order
        self.inputs = collections.deque()    # answers for QInputDialog, in order
        self.answer_yes = True               # answer for yes/no questions
        self.on_dialog = {}                  # dialog class name -> function(dialog) returning its result
        self.started = time.time()
        home = self.work / 'home'
        for key in ('HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'XDG_CONFIG_HOME',
                    'XDG_CACHE_HOME', 'XDG_DATA_HOME'):
            folder = home if key in ('HOME', 'USERPROFILE') else home / key.lower()
            folder.mkdir(parents=True, exist_ok=True)
            os.environ[key] = str(folder)
        os.environ['MPLCONFIGDIR'] = str(home / 'mpl')
        for extra in reversed([self.tree, *(self.tree / p for p in paths)]):
            sys.path.insert(0, str(extra))
        os.chdir(self.work)
        faulthandler.enable()               # a crash in a library then shows where every thread was
        faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST') or limit), exit=True)     # Windows can take twice as long
        sys.excepthook = lambda kind, value, tb: self._uncaught('uncaught error', kind, value, tb)
        threading.excepthook = lambda a: self._uncaught('error in a thread', a.exc_type, a.exc_value, a.exc_traceback)
        warnings.simplefilter('default')
        warnings.showwarning = self._warning
        logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)

    # --- recording -------------------------------------------------------
    def value(self, name, data):
        """Record a number or a numeric array."""
        array = np.array(data)
        if array.dtype.kind not in 'biufc':
            raise TypeError(f'{name}: record numbers with value(), text with text()')
        if name in self.numbers:
            raise ValueError(f'{name} was recorded twice')
        self.numbers[name] = array

    def text(self, name, data):
        """Record a label, message or other text. Paths into work/ are masked."""
        if name in self.texts:
            raise ValueError(f'{name} was recorded twice')
        self.texts[name] = self._mask(str(data))

    def check(self, name, passed, detail=''):
        """Judge a result against independent truth, for example an exact series."""
        self.checks[name] = {'passed': bool(passed), 'detail': self._mask(str(detail))}
        if not passed:
            self.problems.append({'where': name, 'error': f'check failed. {self._mask(str(detail))}'})

    @contextlib.contextmanager
    def step(self, name):
        """Time a step. An error is recorded as a problem and the probe goes on."""
        start = time.time()
        try:
            yield
        except Exception as error:
            self.problems.append({'where': name, 'error': f'{type(error).__name__}: {self._mask(str(error))}',
                                  'trace': self._mask(traceback.format_exc())[-3000:]})
        finally:
            self.seconds[name] = round(time.time() - start, 2)

    def _mask(self, text):
        for path, label in ((self.work, 'WORK'), (self.tree, 'TREE')):
            for form in {str(path), path.as_posix(), str(path).replace('\\', '\\\\'), str(path.resolve())}:
                text = text.replace(form, label)
        return text

    def _uncaught(self, where, kind, value, tb):
        self.problems.append({'where': where, 'error': f'{kind.__name__}: {self._mask(str(value))}',
                              'trace': self._mask(''.join(traceback.format_exception(kind, value, tb)))[-3000:]})

    def _warning(self, message, category, filename, lineno, file=None, line=None):
        source = self._mask(pathlib.Path(filename).as_posix())
        if 'site-packages/' in source:
            source = source.split('site-packages/')[-1]
        self.warned.add(f'{category.__name__} in {source}: {self._mask(str(message))[:200]}')

    # --- driving the interface -------------------------------------------
    def app(self):
        """The QApplication, with modal dialogs answered instead of blocking."""
        from PySide6 import QtCore, QtWidgets
        running = QtWidgets.QApplication.instance()
        if running is None:
            running = QtWidgets.QApplication(['probe'])
            QtCore.qInstallMessageHandler(self._qt_message)
            if os.environ.get('PROBE_JOBS'):
                self._watch_jobs(QtCore)
            self._answer_dialogs(QtWidgets)
        return running

    def _watch_jobs(self, QtCore):
        """Note which thread destroys each job object. One that deletes itself in its own thread can freeze the
        window for good, though only once in thousands of jobs (reviews/window_freeze). Only with PROBE_JOBS=1:
        the note itself runs Python code while Qt deletes the object, which could cause faults of its own."""
        move, main = QtCore.QObject.moveToThread, threading.get_ident()

        def moveToThread(job, thread):
            kind = type(job).__name__
            self.jobs.setdefault(kind, set())
            job.destroyed.connect(lambda: self.jobs[kind].add(
                'the window' if threading.get_ident() == main else 'its own thread'),
                QtCore.Qt.ConnectionType.DirectConnection)
            return move(job, thread)

        QtCore.QObject.moveToThread = moveToThread

    def window(self):
        """GRIM's main window with settings kept in the probe's own folder."""
        self.app()
        from PySide6.QtCore import QSettings
        from GRIM_Backend.ui.app import GrimCutWindow
        window = GrimCutWindow(settings=QSettings(str(self.work / 'settings.ini'), QSettings.Format.IniFormat))
        window.resize(1400, 900)
        window.show()
        self.pump()
        return window

    def pump(self, until=None, timeout=60, what='the interface'):
        """Run the event loop until a condition holds, or briefly without one."""
        app, end = self.app(), time.time() + timeout
        for _ in range(5):
            app.processEvents()
        while until is not None and not until():
            if time.time() > end:
                raise TimeoutError(f'waited {timeout} s for {what}')
            app.processEvents()
            time.sleep(0.005)
        app.processEvents()

    def _qt_message(self, kind, context, message):
        if not any(q in message for q in QUIET_QT):
            self.warned.add(f'Qt: {self._mask(message)[:200]}')

    def _answer_dialogs(self, widgets):
        box, files, asks = widgets.QMessageBox, widgets.QFileDialog, widgets.QInputDialog
        buttons = box.StandardButton

        def told(kind):
            def show(parent=None, title='', text='', *rest, **named):
                self.dialogs.append(f'{kind}: {self._mask(str(title))}: {self._mask(str(text))}')
                return buttons.Ok
            return staticmethod(show)

        def asked(parent=None, title='', text='', *rest, **named):
            self.dialogs.append(f'question: {self._mask(str(title))}: {self._mask(str(text))}')
            return buttons.Yes if self.answer_yes else buttons.No

        for kind in ('information', 'warning', 'critical', 'about'):
            setattr(box, kind, told(kind))
        box.question = staticmethod(asked)

        def next_file(kind, empty):
            def pick(parent=None, caption='', *rest, **named):
                if not self.files:
                    self.problems.append({'where': 'file dialog', 'error': f'unexpected {kind}: {caption}'})
                    return empty
                chosen = self.files.popleft()
                if kind == 'getExistingDirectory':
                    return str(chosen)
                if kind == 'getOpenFileNames':
                    return [str(c) for c in (chosen if isinstance(chosen, (list, tuple)) else [chosen])], ''
                return str(chosen), ''
            return staticmethod(pick)

        for kind, empty in (('getOpenFileName', ('', '')), ('getOpenFileNames', ([], '')),
                            ('getSaveFileName', ('', '')), ('getExistingDirectory', '')):
            setattr(files, kind, next_file(kind, empty))

        def next_input(kind):
            def pick(parent=None, title='', *rest, **named):
                if not self.inputs:
                    self.problems.append({'where': 'input dialog', 'error': f'unexpected {kind}: {title}'})
                    return '', False
                return self.inputs.popleft(), True
            return staticmethod(pick)

        for kind in ('getText', 'getItem', 'getInt', 'getDouble', 'getMultiLineText'):
            setattr(asks, kind, next_input(kind))

        def run_dialog(dialog, *rest):
            kind = type(dialog).__name__
            if kind in self.on_dialog:
                return self.on_dialog[kind](dialog)
            text = dialog.text() if isinstance(dialog, box) else dialog.windowTitle()
            self.dialogs.append(f'{kind}: {self._mask(str(text))}')
            if isinstance(dialog, box):
                return buttons.Yes if self.answer_yes else buttons.No
            self.problems.append({'where': 'dialog', 'error': f'unexpected {kind}: {self._mask(str(text))}'})
            return 0

        widgets.QDialog.exec = run_dialog
        box.exec = run_dialog

    # --- results ----------------------------------------------------------
    def finish(self):
        """Write the results and leave with 0 when nothing went wrong."""
        faulthandler.cancel_dump_traceback_later()
        if self.jobs:
            self.text('job objects are destroyed by', '\n'.join(
                f"{kind}: {' or '.join(sorted(by)) or 'nothing yet'}" for kind, by in sorted(self.jobs.items())))
        np.savez_compressed(self.out / f'{self.name}.npz', **self.numbers)
        (self.out / f'{self.name}.json').write_text(json.dumps({
            'probe': self.name, 'seconds': round(time.time() - self.started, 1), 'steps': self.seconds,
            'texts': self.texts, 'checks': self.checks, 'dialogs': self.dialogs,
            'warnings': sorted(self.warned), 'problems': self.problems}, indent=1, ensure_ascii=False),
            encoding='utf-8')
        print(f'{self.name}: {len(self.numbers)} numeric results, {len(self.texts)} texts, '
              f'{sum(c["passed"] for c in self.checks.values())}/{len(self.checks)} checks, '
              f'{len(self.problems)} problems, {time.time() - self.started:.1f} s')
        for problem in self.problems:
            print(f"  PROBLEM {problem['where']}: {problem['error']}")
        sys.stdout.flush()
        os.chdir(self.out)
        shutil.rmtree(self.work, ignore_errors=True)
        leave(1 if self.problems else 0)


def in_front(window):
    """Bring a window to the front as a user does, with a click on its title bar, and say whether it is there. Windows leaves the window of a script
    behind the others. Then no box in it has the keyboard, and a number that a script types stays in its box without being taken."""
    from PySide6.QtWidgets import QApplication
    for _attempt in range(5):
        QApplication.processEvents()
        if window.isActiveWindow() or sys.platform != 'win32':
            break
        import ctypes
        import ctypes.wintypes
        user = ctypes.WinDLL('user32')
        user.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *[ctypes.c_int] * 4, ctypes.c_uint]
        user.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.wintypes.RECT)]
        handle, frame = int(window.winId()), ctypes.wintypes.RECT()
        user.SetWindowPos(handle, -1, 0, 0, 0, 0, 0x13)             # above all others, same place and size, for the click
        user.GetWindowRect(handle, ctypes.byref(frame))
        user.SetCursorPos(max(frame.left, 0) + 220, max(frame.top, 0) + 14)
        user.mouse_event(2, 0, 0, 0, 0); user.mouse_event(4, 0, 0, 0, 0)
        end = time.monotonic() + 1
        while time.monotonic() < end and not window.isActiveWindow():
            QApplication.processEvents(); time.sleep(.01)
        user.SetWindowPos(handle, -2, 0, 0, 0, 0, 0x13)
    return window.isActiveWindow()


def leave(code):
    """End at once. On Windows os._exit still runs the clean-up of every loaded library, which can crash after
    the results are written. probe_shell checks separately that the application itself closes cleanly."""
    for stream in (sys.stdout, sys.stderr):  # what was printed is lost otherwise
        if stream:
            stream.flush()
    if sys.platform == 'win32':
        import ctypes
        kernel = ctypes.WinDLL('kernel32')
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        kernel.TerminateProcess(kernel.GetCurrentProcess(), code)
    os._exit(code)


def point_targets(az, el, f_ghz, pols=('VV', 'HH')):
    """Exact complex field of six fixed point scatterers, shaped (az, el, f, pol)."""
    where = np.array([[0, 0, 0], [.6, .1, 0], [-.45, .3, .1], [.2, -.55, -.05], [-.3, -.35, .2], [.75, -.2, .02]])
    size = np.array([1, .8, .5 + .2j, .6j, -.35, .15 - .3j])
    a, e = np.radians(np.asarray(az, float)), np.radians(np.asarray(el, float))
    look = np.stack(np.broadcast_arrays(np.cos(e)[None, :] * np.cos(a)[:, None],
                                        np.cos(e)[None, :] * np.sin(a)[:, None],
                                        np.sin(e)[None, :] * np.ones_like(a)[:, None]), -1)
    k = 2 * np.pi * np.asarray(f_ghz, float) / .299792458
    path = np.einsum('aex,px->aep', look, where)
    field = np.einsum('p,aefp->aef', size, np.exp(2j * k[None, None, :, None] * path[:, :, None, :]))
    gain = {'VV': 1.0, 'HH': .9 * np.exp(.3j), 'VH': .05, 'HV': .05j}
    return np.stack([field * gain[p] for p in pols], -1)
