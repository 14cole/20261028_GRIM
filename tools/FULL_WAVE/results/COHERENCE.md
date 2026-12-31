# Phase changes that pass a magnitude check

Replay the [isolated conductor sweeps](MATCHED.md) without solving again. Use the fine control as the first argument to the in-run verification function. The sign below is fine minus the candidate. Take all 360 equatorial angles and both co-polar channels of the 100 inch assembly rocket. A change measures sensitivity, with unknown physical error.

Compute the distance between two complex amplitudes divided by the larger magnitude. The thresholds below equal the relative distance for a change in magnitude alone of 1 dB or 3 dB. A sample counts in the main set if either field reaches −40 dB relative to the fine peak. Between −40 and −80 dB use the weaker threshold. Continue recording changes at deeper nulls but exclude them from the alerts.

The relative limits are 0.108749 and 0.292054. Extra counts samples whose magnitudes agree within the indicated threshold but whose complex difference is larger. List all such cases in [the CSV](coherent_misses.csv). Use the absolute principal angle in degrees for the largest extra phase. The first two error columns use the entire cut, including its weakest contributions.

| GHz | Candidate | ΔF / fine peak | Worst ΔF in m | Main >1 dB | Main extra | Weak >3 dB to −80 | Weak extra | Largest extra phase |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | Standard | 0.01071 | 0.014395 | 48 | 26 | 0 | 4 | 26.344 |
| 1.5 | Fins axial | 0.004358 | 0.0058593 | 4 | 4 | 0 | 0 | 6.958 |
| 1.5 | Fins auto | 0.004358 | 0.0058592 | 4 | 4 | 0 | 0 | 6.958 |
| 1.5 | External dense | 0.01489 | 0.020013 | 58 | 113 | 0 | 0 | 20.188 |
| 3 | Standard | 0.003479 | 0.0052272 | 14 | 24 | 8 | 14 | 29.801 |
| 3 | Fins axial | 0.003077 | 0.0046222 | 2 | 4 | 0 | 2 | 42.261 |
| 3 | Fins auto | 0.003077 | 0.0046222 | 2 | 4 | 0 | 2 | 42.272 |
| 3 | External dense | 0.01095 | 0.016449 | 147 | 88 | 19 | 26 | 177.970 |
| 4 | Standard | 0.002692 | 0.0082337 | 10 | 10 | 4 | 18 | 28.759 |
| 4 | Fins axial | 0.001416 | 0.0043299 | 0 | 4 | 4 | 6 | 37.499 |
| 4 | Fins auto | 0.001416 | 0.0043298 | 0 | 4 | 4 | 6 | 37.500 |
| 4 | External dense | 0.007741 | 0.023674 | 63 | 56 | 43 | 50 | 54.032 |

Recompute this table and its exceptions from the checked-in fields with `python -m checks.coherence`. The linked comparison gives the processor, wall time and peak memory of each original sweep. See [the verification tests](../checks/test_review.py) for surface and volume round trips, zeros, reordering, phase wrapping and interrupted output.
