# UPD-277, PO Solver: a 0 among the frequencies can no longer end GRIM

Commit `58baf5e7`, one commit on top of `main` b11e0766. The PO Solver session's answer to the fault found in [the review of UPD-276](../UPD-276/README.md).

**Result: right.** RESULT_LINE

## What it does

With **Full wave** checked and a 0 among the frequencies, as while typing 0.5, going to another window and back ended GRIM without a message (Python 3.11 only, in `main` since UPD-274).

- No time is told while a frequency is not above 0, with any method. **Solve** says "Enter frequencies above 0 GHz, from low to high.", as before.
- The plan of a full-wave run is made where its errors are caught, which covers numbers such as 1e-300.
- Four smaller ones of the same kind: the time of the round body at frequencies above 1e100 GHz, a range from -1e308 to 1e308, the dots of the looks at 1e30 degrees, and "covers 1 to 1 GHz" for a coating file with a single row.

## Checked

| Check | Before (`b11e0766`) | With the update |
|---|---|---|
| 0 typed, then another window, another tab and back, Python 3.11 ([`odd_entries.py … away`](../UPD-276/odd_entries.py)) | GRIM crashes | runs on |
| 489 entries from 1e-323 to 1.7e308, lists and ranges, with each method, the window activated after each ([`more_entries.py`](more_entries.py)), Python 3.11 | crashes at the first 0 | none raises an error |
| the same with Python 3.13 | 110 raise an error | none |
| the same with a coating on every block | not run | none raises an error |
| the samples of 4,000 random ranges and the dots of 4,000 random sets of looks | | the same |

- Read line by line: `samples()` never returns an empty tuple, so the new `min(samples)` can't fail. The error texts of a coating file say one frequency or a range, both sides alike.
- The new test ends Python 3.11 with the crash when it runs on the old code, as the session says, and passes on the new one with 3.11 and 3.13.
RUNS_LINE

## Left as it is

At frequencies that nobody types the time can read "Takes inf hours" (above 1e100 GHz with the round body) or "Takes nan hours" (1e-323 GHz beside 1 GHz with **Full wave**).
