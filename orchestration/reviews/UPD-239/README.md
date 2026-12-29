# UPD-239: Waterfall averages over frequency in one step

Plotting session, commit `ac2452b9`, on top of `main` with UPD-238. Reviewed on 2026-12-29, in `main` since then as 86a88420. The owner approved the speedup on that day.

**Result: the same numbers, about 15 times faster.** The mean over frequency was already there after the first pass, but was added up again one frequency at a time. Only dBke needs that, because its reference depends on the frequency; it keeps its old way and its old time.

| 7,200 azimuths by 2,000 frequencies | Before | Now |
|---|---|---|
| The average alone, single precision, this machine | 6.9 s | 0.5 s |
| The average alone, double precision, this machine | 6.9 s | 0.5 s |
| dBke, double precision | | 7.9 s |
| From the click to the finished picture (the session's measurement) | 10.8 to 11.4 s | 0.7 s |

It takes no more memory than before (57 MB on top of the sweep, before 55 to 57 MB).

## Checked

[`waterfall_means.py`](waterfall_means.py), seeds 1 and 2: 440 random sweeps with missing, zero and infinite samples, whole rows without a sample, 0 and 360 degrees both stored, complex and power-only data, single and double precision, dBsm, dB and dBke, random subsets in random order; every choice of the two axes, dB, linear and phase, averages and single cuts.

- 9,774 pictures, before against now: the same blank cells in all of them. Averages over frequency differ by 6e-14 dB at most, everything else is equal bit for bit.
- Averages over frequency against a plain mean of the samples: none off by more than 6e-14 dB.

Read: the sum is made in double precision, as the old loop did, so single-precision sweeps don't lose accuracy. The window, the slider, a recorded script and the PPT tab all go through the same function.

**Complete runs** on the version that is now `main`: Linux 120 of 120 files, 1,591 tests, all 2,308 recorded results the same as before. Windows: tests 106 of 106 files, probes 14 of 14, 3,460 random actions without an error. 935 more on Linux in the Plotting tab alone, without an error.

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore waterfall_means.py CHECKOUT SEED COUNT OUT.npz
    python waterfall_means.py compare OLD.npz NEW.npz
    OPENBLAS_NUM_THREADS=1 python -W ignore waterfall_means.py CHECKOUT time single
