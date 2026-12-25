# GRIM can crash when a dialog closes while a file loads

**State: cause found, a remedy is being tried.** The fault is in PySide6, the library between Python and Qt. `main` has had it all along, and none of the open updates touches it.

## What happens

1. A dialog has a row of widgets that was filled first and then added to the dialog, as Qt code usually does. PySide6 then keeps a list of these widgets in the row.
2. The dialog closes, and Qt deletes it in the window's thread. PySide6 lets go of each widget in the list, and clears the list only after the last one. While Qt deletes a widget, PySide6 gives other Python threads a turn.
3. If one of these threads loads a file and Python collects garbage in it at that moment, the collector follows the list to a widget that is gone. GRIM ends without a message, and what was not saved is lost.

`smallest.py` does this in 80 lines without any of GRIM. With Python 3.12 it crashes within 2 seconds, after 1 to 50 closed dialogs. With Python 3.11 it is much rarer.

## How it was found

- Random use of GRIM on a Windows machine crashed once, with no useful trace.
- `hunt.py` repeated that under a debugger on six machines, 72 runs of 240 seconds. Five of them crashed: 2 of 36 on `main`, 3 of 36 with the six Plotting updates. All five have the same call stacks: the window's thread in `QBoxLayout::~QBoxLayout`, `Shiboken::Object::destroy`, waiting for its turn, and a loading thread in the garbage collector, reading freed memory.
- In one of the five the actions before were: drop a CSV file, close the window that asks for its columns, drop the next file.

## My earlier suspicion was wrong

I had suspected the classes of two dialogs that are made while GRIM runs, because only the collector can free them. Freeing them in another thread more than 2,200 times on Windows did no harm (`collect_elsewhere.py`, `cycles.py`).
