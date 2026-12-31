# GRIM can crash when a dialog closes while a file loads

**State: cause found, remedy in `main` (UPD-085).** It is one line in `requirements.txt`, tested on Windows. The Assembly session, which wrote these lines for UPD-072, made it.

Only PySide6 6.12.0 has this fault, the version that `main` asked for on Windows before. PySide6 is the library between Python and the windows. None of the updates on the board brought it.

## What happens

1. A dialog has a row of widgets that was filled first and then added to the dialog, as Qt code usually does. PySide6 then keeps a list of these widgets in the row.
2. The dialog closes, and Qt deletes it in the window's thread. PySide6 6.12.0 lets go of each widget in the list, and clears the list only after the last one. While Qt deletes a widget, PySide6 gives other Python threads a turn.
3. If one of these threads loads a file and Python collects garbage in it at that moment, the collector follows the list to a widget that is gone. GRIM ends without a message, and what was not saved is lost.

## Which versions

`without_pause.py`: dialogs are made and deleted while another thread collects without pause. It has no line of GRIM in it. All numbers in this section are with `PYTHONMALLOC=debug`, which overwrites what Python frees.

| PySide6 | Windows | Linux |
|---|---|---|
| 6.11.1 | 100,000 dialogs, no crash | 65,000, no crash |
| 6.11.3 | not tried | 46,000, no crash |
| **6.12.0** | **Crash at once, every time** | **Crash within the first two dialogs, every time** |
| 6.12.1 | not tried | 48,000, no crash |

Without this setting the freed memory mostly keeps its old content for a while, and reading it does no harm. 6.12.0 then crashed in some runs of the order `nested` and in none of the order `row`. The Assembly session noticed that. So in ordinary use the crash is rare: my random use met it once in many hours.

`close_while_loading.py`: GRIM's own window on Windows. Datasets load again and again while the window that asks for a table's columns opens and closes.

| | 6.12.0 | 6.11.1 |
|---|---|---|
| Python collects as always | 1 of 4 runs crashed, 1,028 windows closed | 0 of 4, 4,211 windows |
| Python collects after 60 new objects rather than 700 | 8 of 8 crashed, 352 windows | 0 of 8, 4,808 windows |

## Remedy

`tried_pyside.diff`: PySide6 6.11.1 on every system. Other systems have it already.

- **All tests on Windows with it**, together with every update up to UPD-084: 66 of 66 files, 14 of 14 probes, 17,800 random actions without an error.
- **Setup over an installation that is already there** (`../UPD-072/setup_again.py`, with `Setup_GRIM.bat` itself): right on Server 2022 and 2025, in 16 and 23 seconds. pip writes "ERROR" about `pyside6-pdf` and `pyside6-webengine`, which stay at 6.12.0. GRIM uses neither. Setup ends with "Setup complete".
- 6.12.1 does not have this fault either, but GRIM does not start when it is installed over 6.12.0 (see `../UPD-072/README.md`).
- The Assembly session installed it over 6.12.0 in a new Linux environment: GRIM opens with all seven tabs.
- `ends_well.py`: GRIM opened, used and closed as by a person, on Windows. It ends properly in 24 of 24 runs, with either version.
- Whoever has GRIM on Windows needs to run `Setup_GRIM.bat` once more. Until then the old version stays.

I had also tried to keep Python's collector in the thread of the windows, 50 lines in GRIM. It works as well (0 of 16 runs crashed), but with 6.11.1 it is not needed.

## How it was found

- Random use of GRIM on a Windows machine crashed once, with no useful trace.
- `hunt.py` repeated that under a debugger on six machines, 72 runs of 240 seconds. Five of them crashed: 2 of 36 on `main`, 3 of 36 with six more updates. All five have the same call stacks: the window's thread in `QBoxLayout::~QBoxLayout`, `Shiboken::Object::destroy`, waiting for its turn, and a loading thread in the garbage collector, reading freed memory.
- In one of the five the actions before were: drop a CSV file, close the window that asks for its columns, drop the next file.
- The same hunt with 6.11.1 on two more machines: 24 runs, no crash.

## Two conclusions of mine that were wrong

- I had suspected the classes of two dialogs that are made while GRIM runs, because only the collector can free them. Freeing them in another thread more than 2,200 times on Windows did no harm (`collect_elsewhere.py`, `cycles.py`).
- I had written that the crash is rarer with Python 3.11. I had compared 6.12.0 on Python 3.12 with 6.11.1 on Python 3.11. The version of PySide6 made the difference: with 6.12.0 it crashes on both.

## A second way: an error inside a method that Qt calls, with Python 3.11

Found on 2026-12-31 in random use, on switching to the PO Solver tab. It has nothing to do with the fault above.

GRIM's windows replace methods that Qt calls, such as `showEvent`, `event` and `paintEvent`. If compiled code raises an error in one of them, PySide6 crashes while it reports the error, and GRIM ends without a message. Compiled code raises for a division by zero, an index beyond the end, `int("abc")`, `len(None)` or a widget that is deleted already. An error of `raise` in Python code is only told on the console, and GRIM goes on.

[`error_in_override.py`](error_in_override.py) shows it without a line of GRIM:

| | Python 3.11 | Python 3.12 and 3.13 |
|---|---|---|
| PySide6 6.10.3, 6.11.1 (the one GRIM asks for), 6.12.1 | crash, every time | no crash, the error is told |

This is on Linux, where 6.11.0, 6.11.2 and 6.11.3 crash with Python 3.11 as well. On Windows 6.11.1 with Python 3.11 was tried ([`override_on_windows.py`](override_on_windows.py)): it crashes, too. So another PySide6 is no remedy; Python 3.12 or later is one. `Setup_GRIM.bat` takes the newest Python on the computer when it makes `.venv`.

The one place in GRIM that was known, the PO Solver tab with **Full wave** checked and 0 among the frequencies, is corrected in [UPD-277](../UPD-277/README.md). It was found in the review of [UPD-276](../UPD-276/README.md).
