# UPD-174: Cancel ends a GHOST run within a second

- **Version:** `1f9d7ca8`, from the GHOST session. The owner approved it, the session says. It corrects a point from the review of [UPD-164 to 166](../UPD-166/README.md).

**State: right, and merged into `main` as `711b75af`.**

## What was wrong

- **Cancel** waited two full seconds when several processes solved the frequencies.
- It could wait forever when one of these processes had just ended by itself, for example because the memory was full.

## Checked

The code and its tests read in full, and two scripts: [stops.py](stops.py) for the solver alone and [in_window.py](in_window.py) in GHOST's window.

| | Before | Now |
| --- | --- | --- |
| From **Cancel** until the page can be used, 2-D outline | 1.1 to 2.1 s | 0.1 to 0.2 s, on Windows up to 0.6 s |
| The same for a round body | 2.2 s | 0.3 s, on Windows up to 0.8 s |
| A process ended in the moment when it asks for Cancel | 3 of 5 runs hung | none of 40 |

| | Result |
| --- | --- |
| The next run after a canceled one | the same values, to the last digit |
| Processes left behind after Cancel | none |
| The run's own folder deleted while GHOST solves | the run ends with the right values |
| Cancel, then closing GRIM | GRIM closes |

## Tests

The figures stand on the page of [UPD-171](../UPD-171/README.md#tests).
