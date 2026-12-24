# Review of UPD-015, UPD-016 and UPD-017: a crash and a frozen window

Three small fixes for faults that were on `main` before any of these updates. Checked on 2026-12-24, on Windows and Linux.

| Update | Commit | What it cures | Result |
|---|---|---|---|
| UPD-015 Datasets | 325debcf | The program could crash after Undo Delete | **Merge** |
| UPD-016 PPT | 38190359 | The window could freeze when an export ended | **Merge** |
| UPD-017 Datasets | 3ad8354a | The window could freeze or crash when any dataset job ended | **Merge** |

UPD-015 and UPD-017 are single commits taken from the Plotting branch without the commits below them.

## Checked

- **Undo Delete.** `../../checks/probes/probe_imports.py` crashed in every Windows run of `main`. With the fix it passed in
  all four Windows runs. It repeats four kinds of work for 40 seconds each.
- **Frozen window.** The cause, the proof and the numbers are in [`../window_freeze/README.md`](../window_freeze/README.md).
- All test files pass on Windows with Python 3.11, also with the eight other updates of that day merged. The recorded results
  of the area checks equal those of `main`.
- The new tests fail on `main` and pass here: `test_undo_delete`, `test_ppt_jobs`, `test_background_jobs`.

## Small, for later

- **`test_undo_delete` fails on Linux with Python 3.11.** PySide6 6.12.0 loses count of `None` there and ends the process, with
  or without this update. Windows and Python 3.12 or newer are not affected. Please skip the test for that combination.
- **A finished job can leave a dead thread object behind for a moment.** On Windows, asking whether a job runs then raises
  "Internal C++ object (QThread) already deleted". It is rare, and it was seen in the timer of the action recorder, where
  nothing is lost because the next tick succeeds. On `main` too. In `_try_start_background_job`, connect
  `_on_background_thread_finished` before `thread.deleteLater`.
