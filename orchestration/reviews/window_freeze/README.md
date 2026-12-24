# The window can freeze or crash when a background job ends

Found on 2026-12-24 while checking FREDDY's corrections. No submitted update caused it. "`main`" below means the state
before the fixes.

**Where it stands:** fixed on `main` in every tab, with UPD-014 to UPD-018. The second fault, further down, is fixed for
Assembly. It is still open for dataset jobs and PPT exports.

**What happens.** Right after a job such as opening a file, adding datasets, exporting, building or solving, GRIM sometimes
stops answering for good, or it ends with an access violation. Unsaved work is lost either way. This is the real application
on Windows, where each window repeated small jobs for seven minutes:

| Repeated work | `main`: frozen | `main`: crashed | `main`: finished | With the fix |
|---|---|---|---|---|
| Open a file, add it, delete both | 8 of 12 windows | 4 | 0 | 22 of 22 finished |
| Add two datasets, delete the result | 6 of 12 | 0 | 6 | 19 of 19 finished |
| The same with an ISAR image in between | 0 of 6 | 0 | 6 | 7 of 7 finished |

**Why.** The job object deletes itself in the thread it ran in: `worker.finished.connect(worker.deleteLater)`. While Qt
deletes an object, it holds one of the 131 locks that all signal connections share, and notifies the connected `QThread`
object. PySide looks for a Python version of that notification, so the thread waits for Python's lock. If the window holds
Python's lock at that moment and a Qt call of its own needs the same connection lock, both wait forever. The debugger showed
exactly this, on Windows and on Linux:

- job thread: `QObject::~QObject`, `Sbk_GetPyOverride`, `PyGILState_Ensure`
- window: `setPlainText`, `QAbstractSlider::setRange`, `QMetaObject::activate`, `QBasicMutex::lockInternal`

**Fix.** Let the window delete the job object. Remove the `deleteLater` connection, and drop the last reference in the slot
that runs after `thread.finished`. Most places drop it there already. `tried_fix.diff` changes every place on `main`
d5d82b68. It removes 19 lines and adds 6.

| Tab | Places on `main` |
|---|---|
| Plotting, for all dataset jobs | `ui/dataset_actions.py:652` |
| Assembly | `tree.py:2660` and `2749`, `panel.py:4847`, `interference.py:163`, `placement_editor.py:404`, `response_comparison.py:274` |
| PPT | `reports/workflow.py:390`, `reports/workspace.py:3182` |
| GHOST | `ui/line_expansion.py:644`, `ui/solver.py:1831` and `2296` |

`tree.py:2749` and the last three in Assembly delete the object when the thread ends. That didn't freeze in my tests, but it
takes the same two locks. Job classes that are themselves a `QThread`, as in FREDDY, are not affected. Neither are jobs in
Qt's thread pool (plots, ISAR, Assembly's library search, the CEM tools): the objects they release only send signals.
`minimal.py in_pool` ran 6,000 of them without a freeze.

**A second fault in the same places: a job started at the wrong moment.** The Assembly session found it. These tabs ask
`thread.isRunning()` to decide whether a job is active. Between the end of the thread and the slot that clears it away, the
answer is already no. A job started then takes the place of the old one, and the slot drops the new one while it runs. In
the Datasets table its result never arrives, and GRIM counts itself as idle. A person hardly ever meets that moment, the
replay of recorded actions can. `job_gap.py` shows it for dataset jobs and PPT exports
(`../UPD-009_to_012/run.sh CHECKOUT ../window_freeze/job_gap.py`).

- Fix: count a job until the slot has run, `return self._thread is not None`.
- Places: `ui/dataset_actions.py:564`, `reports/workspace.py:909`, and Assembly, which has it in a01d6dbe. GHOST gives every
  run a number and is not affected. FREDDY hands the question to its own workspace.
- For dataset jobs this also ends the "Internal C++ object (QThread) already deleted" messages of the action recorder.

**Checks**

- `python minimal.py as_now` is a tiny program without GRIM. It freezes within seconds. `python minimal.py in_window` does
  not.
- `../../checks/probes/probe_freeze.py` repeats dataset jobs in the real application.
- For a test that needs no luck, connect `worker.destroyed` with `Qt.ConnectionType.DirectConnection` to a function that
  notes `threading.get_ident()`. It must be the window's thread. Before the fixes it was the job's for all 16 kinds of job.
  On `main` 3c15c655 it is the window's for all 16. With `PROBE_JOBS=1` the area checks list it.
- `../../checks/static.py` now reports every update that adds the pattern.
