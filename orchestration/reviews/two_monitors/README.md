# GRIM ends when its window goes to a monitor with another scaling

**State: cause found, a remedy tried.** The FREDDY session is asked to make it. The fault is older than all updates on the board.

## What happens

Open GRIM, open the FREDDY tab, then drag the window from a monitor at 100 percent to one at 150 percent. GRIM ends at once, without a message. Without a visit to the FREDDY tab nothing happens.

`two_monitors.py` does this with three simulated monitors:

| | Python 3.11 | Python 3.12 |
|---|---|---|
| All tabs but FREDDY opened | Right | Right |
| All tabs opened | **GRIM ends**: access violation on Windows, segmentation fault on Linux | An error is reported, GRIM goes on |
| All tabs opened, with `tried_name.diff` | Right | Right |

The version of PySide6 makes no difference (6.11.1 and 6.12.0).

## Cause

`SweepResultsPanel` in `tools/FREDDY/ibc/sweep_results.py` keeps the box "Metric" as `self.metric`. A window class of Qt already has a function `metric()`, which tells the size and the resolution of the widget. Qt asks for it when the scaling changes. PySide6 finds the attribute first and calls it, and a box cannot be called. With Python 3.11, PySide6 crashes while it reports an error of this kind.

## Remedy, tried

`tried_name.diff` calls the attribute `self.quantity`, 17 lines in that one file. Nothing else uses it. FREDDY's nine test files pass with it.

I went through all 170 window classes of GRIM by their source. This is the only attribute that hides a function that Qt calls.

## Good to know

With Python 3.11, whatever the version of PySide6, some Python errors in a function that Qt calls (drawing, an event, a table's data) end GRIM: `1 / 0`, `int("x")`, wrong arguments. A `KeyError`, or an error raised by GRIM's own code, is only reported. With Python 3.12 all of them are only reported.
