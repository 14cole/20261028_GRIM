# Errors when GRIM's window goes to a monitor with another scaling

**State: corrected in `main` (UPD-086).** The FREDDY session made the change. The fault was older than all updates on the board.

**This page used to say that GRIM ends. That was wrong for real use.** It only ends in the simulation below.

## What happened

Open GRIM, open the FREDDY tab, then drag the window from a monitor at 100 percent to one at 150 percent, or change the scaling in the settings of Windows. Qt asks every widget for its resolution then, and FREDDY's panel with the results answered with an error, four or five times per change.

| | Before | With UPD-086 |
|---|---|---|
| `real_scaling.py`: the real display of a Windows machine, set to 125, 150 and 100 percent while GRIM is open, also with a dialog open | Errors in the console, GRIM goes on. `Launch_GRIM.bat` opens no console, so nobody saw them | No error. Every plot is sharp after every change |
| `two_monitors.py`: three simulated monitors, Python 3.11 | GRIM ends (access violation on Windows, segmentation fault on Linux) | Right |
| The same with Python 3.12 | Errors, GRIM goes on | Right |

The version of PySide6 makes no difference (6.11.1 and 6.12.0).

Why the simulation is worse: my script moves the window there, so Python code makes Qt ask. PySide6 then hands the error back to that code, and with Python 3.11 this can end the program. On a real display the question comes from Qt's event loop, and PySide6 only reports the error.

## Cause

`SweepResultsPanel` in `tools/FREDDY/ibc/sweep_results.py` kept the box "Metric" as `self.metric`. A window class of Qt already has a function `metric()`, which tells the size and the resolution of the widget. PySide6 finds the attribute first and calls it, and a box cannot be called.

The box is `self.quantity` now, 17 lines in that one file (`tried_name.diff`). Nothing else uses it. I went through all 170 window classes of GRIM by their source. This was the only attribute that hides a function that Qt calls.

## Checks of UPD-086

The change is the tried one, with a new test that asks every widget of FREDDY's window for its resolution. The test fails without the change, with Python 3.11 and 3.12, and passes with it.

| Check | Result |
|---|---|
| `real_scaling.py` and `two_monitors.py` | Right, see above |
| `random_monitors.py`: all tabs used at random while the window goes from one simulated monitor to another | Windows: 10,187 actions and 59 changes of the monitor without an error |
| Random use on the real display of a Windows machine | 10,765 actions without an error |
| All tests and probes | Linux 80 of 80 files, none of 2,330 recorded results changes. Windows 65 of 66 files and 14 of 14 probes. The last file, `test_po_solver`, ran out of its 30 seconds on the busy machine and passes alone (see `../UPD-078/README.md`) |

## Good to know

With Python 3.11, some errors end the program when they happen in a function that Qt calls (drawing, an event, a table's data) and Python code made Qt call it, for example with `grab()` or `repaint()`: `1 / 0`, `int("x")`, wrong arguments. A `KeyError`, or an error raised by GRIM's own code, comes back to the caller. With Python 3.12 all of them do. From the event loop they are only reported, with every version.
