# UPD-244, FREDDY: two faults and two guide sentences from Codex's second review (F30, F38, F39, F32)

6c768b63, on `main` 030e6faf. The findings stand on [the page about Codex's second round](../../cross_review/results/codex_second_round/README.md).

**1. Damaged Touchstone files are refused, with the line.** 4,000 random two-port files ([`touchstone_random.py`](touchstone_random.py), seed 1): version 1 and 2, four units, three formats, frequencies up or down, with and without noise data, whole or with one damage each.

| | `main` | UPD-244 |
| --- | --- | --- |
| Row cut short, version 1 | 4 of 370 read in part | all refused |
| Row cut short, version 2 | 5 of 305 read in part | all refused |
| Half a row repeated, version 1 / 2 | 168 of 338 / 154 of 318 read in part | all refused |
| Row missing or end missing, version 2 | 320 of 320 / 333 of 333 read in part | all refused |
| Row missing or end missing, version 1 | read in part (635 of 646) | the same: such a file names no number of rows |
| Whole files | 679 of 694 read | the same files read |

The 15 whole files that both refuse have noise data and frequencies that go down. They are refused with the line, not read wrongly. 18 files written by hand ([`touchstone_cases.py`](touchstone_cases.py)): everything that `main` reads is still read, except a version 1 file with half a row in the middle, which `main` read in part.

**2. The table beside "Tolerance envelope" shows the worst analyzed reflection.** [`table_beside_envelope.py`](table_beside_envelope.py) opens the view on the Impedance and the Off Angle page after each of the four choices in another view, and compares the table with the highest curve in the plot and with the file from "Export comparison CSV". `main`: 6 of 8 wrong (-10.193 or -11.281 dB beside a curve that reaches -9.402 dB). UPD-244: 8 of 8 right, the box is hidden, and the column's title "Worst analyzed (dB)" fits.

**3. Guide.** Both sentences read as asked for.

    OPENBLAS_NUM_THREADS=1 python -W ignore touchstone_random.py CHECKOUT 1 4000
    OPENBLAS_NUM_THREADS=1 xvfb-run -a python -W ignore table_beside_envelope.py CHECKOUT [PICTURE.png]

## Tests

- FREDDY's 195 tests pass on Python 3.11 and 3.13 (there 53 need the window and are skipped).
- All 107 test files and 14 probes pass on Windows, together with UPD-245 (run 52660874085, tree b7a376dd).
- Random use: FREDDY tab 7,495 actions on Linux and whole GRIM 4,520 on Windows without an error. An earlier Windows run (4,259 actions) met one, in Matplotlib's own "Customize" window with the axis scale "logit". It has nothing to do with this update.
