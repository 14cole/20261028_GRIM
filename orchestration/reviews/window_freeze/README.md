# The window can freeze for good when a background job ends

Found on 2026-12-24 while checking FREDDY's corrections. It is on `main`, and no submitted update caused it.

**What happens.** GRIM sometimes stops answering right after a job such as opening a file, adding datasets, exporting,
building or solving. It never recovers, so unsaved work is lost. In the real application on Windows, 7 of 18 test windows
froze within seven minutes:

| Repeated work | Windows frozen | After |
|---|---|---|
| Open a file, add it, delete both | 6 of 6 | 217 to 1,519 rounds |
| Add two datasets, delete the result | 1 of 6 | 23 rounds |
| The same with an ISAR image in between | 0 of 6 | |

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
takes the same two locks. Job classes that are themselves a `QThread`, as in FREDDY, are not affected.

**Checks**

- `python minimal.py as_now` is a tiny program without GRIM. It freezes within seconds. `python minimal.py in_window` does
  not.
- `../../checks/probes/probe_freeze.py` repeats dataset jobs in the real application.
- For a test that needs no luck, connect `worker.destroyed` with `Qt.ConnectionType.DirectConnection` to a function that
  notes `threading.get_ident()`. It must be the window's thread. On `main` it is the job's for all 16 kinds of job.
- `../../checks/static.py` now reports every update that adds the pattern.
