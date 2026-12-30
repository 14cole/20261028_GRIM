# UPD-258: PO Solver runs with many frequencies take about half the time or less

PO Solver session, commit `596312f7`, on top of [UPD-257](../UPD-257/README.md). Reviewed on 2026-12-30. It is the second of the two speedups that the owner approved on 2026-12-29.

**Result: right. The levels stay the same, and the gain grows with the number of frequencies.** With one frequency there is hardly any.

## What is new

For every triangle and every ray, the solver sums up the phase over its area at each frequency. That sum is now made by a small compiled library, `ghost_phase` (35 KB on Windows). Without it, GRIM takes the way it took before.

## Run times

Example rocket, 360 looks, all bounces, from the start of the run to the finished file, without and with the library ([`on_windows.py`](on_windows.py)):

| Frequencies | Here, Linux, 4 cores | Windows runner, 2 cores |
| --- | --- | --- |
| 1 | 4.6 and 5.0 s | 6.8 and 6.3 s |
| 41 | 16.1 and 5.7 s | 25.7 and 8.8 s |
| 201 | 60.8 and 11.8 s | 100 and 17.2 s |

**A coated body gains less,** because its reflection is still worked out by NumPy for each triangle, ray and frequency. The same rocket with the example's magnetic coating all over (`on_windows.py CHECKOUT coated`), here on Linux: 4.7 and 4.6 s with 1 frequency, 28.4 and 18.4 s with 41, 136 and 67 s with 201.

## Checked

| What | Result |
| --- | --- |
| The code, read completely | no fault found |
| Both libraries built again here from the source with the compiler that the guide names | the same files, byte for byte |
| The library's sines and cosines against 80 digits, phases from 0 to 100 million ([`library_same.py digits`](library_same.py)) | as exact as NumPy's |
| 108,554 random sums here and 35,505 on Windows, library against NumPy ([`library_same.py sums`](library_same.py)) | none further apart than a billionth of each triangle |
| 35 random bodies here and 30 on Windows, bare and coated, with and without it ([`library_same.py bodies`](library_same.py)) | at most 5e-13 dB apart, down to 100 dB below the peak |
| The whole runs of the table above | at most 4e-12 dB apart |
| Stop during a long run with 401 frequencies | ends after 0.13 to 0.23 s; no file is left |
| The library left out | the same levels, no message, and `check_speed_paths.py` says so |
| The tab's own estimate of the run time | with the library within 15% of the run here, for 1, 41 and 201 frequencies |
| The tests with Python 3.13, the complete Linux and Windows runs together with UPD-256, 257, 259 and 260 | all passed |
| [Random use](../../checks/random_use.py) of the PO Solver tab with the same updates, 200 s | no error, 39 results saved |

**With one frequency a short run can take half a second longer.** 360 looks at the example rocket take 5.4 s instead of 4.9 s here (the middle of five runs). GRIM starts further processes when at least 5 seconds of work are left. The library saves just enough that this run stays below that limit and goes on in one process. With 1,440 looks both start processes, and the run takes 13.2 s instead of 13.9 s. Nothing needs to change.

## What stays

It is one more compiled file for GRIM to look after, like the eight it has. Both files, for Windows and Linux, are listed with their checksums, and `build.py --reproduce-rays` builds them again.

## Start

`python -W ignore on_windows.py CHECKOUT [library] [whole] [coated] [stop] [tab]` (Windows and Linux), `python -W ignore library_same.py CHECKOUT digits SEED COUNT | sums SEED SECONDS | bodies SEED SECONDS`.
