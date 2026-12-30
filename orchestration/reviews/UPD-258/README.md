# UPD-258: PO Solver runs with many frequencies take less than half the time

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
