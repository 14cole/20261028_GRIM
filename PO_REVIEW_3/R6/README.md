# R6 · Do the previous ranking thresholds transfer to a measured pair?

**Reject the Round 2 thresholds for this comparison. They selected the wrong sign on 328 of 500 single VV looks and all 249 selected 30° VV averages on the open and closed metal PRIME aircraft.**

The 249 are overlapping windows in seven contiguous runs across one pair. They are evidence of failure on this pair. They cannot establish a population error rate or justify reversing the rule. Of those 249, 156 also missed the size of the change by over 3 dB. On the 128 selected windows for which the second pair of physical models supported the measured direction under the [frozen protocol](protocol.md), all 128 signs were wrong. There was no previous HH threshold to test.

![30 degree window centers and selected changes](windows.png)

## Results

Each cell in the first four columns is correct sign / available. No reference ties occurred. The fifth and sixth columns count errors strictly greater than 3 dB in the **change**, including wrong signs. The final two show sign agreement on samples meeting the previous PO thresholds, with a separate robustness check. Windows integrate linear power before conversion to dBsm.

| Width | PO VV | PO HH | UT VV | UT HH | PO change misses VV / HH | UT misses VV / HH | Selected VV | Selected VV, second scale check |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Single | 460/1083 | 558/1083 | 810/1083 | 832/1083 | 470 / 325 | 110 / 99 | 172/500 | 104/286 |
| 2° | 438/1071 | 553/1071 | 795/1071 | 811/1071 | 441 / 296 | 84 / 73 | 164/470 | 102/272 |
| 5° | 420/1053 | 540/1053 | 792/1053 | 762/1053 | 400 / 220 | 45 / 38 | 141/426 | 90/254 |
| 10° | 397/1023 | 547/1023 | 798/1023 | 724/1023 | 333 / 130 | 16 / 18 | 124/399 | 65/237 |
| 30° | 299/903 | 479/903 | 673/903 | 648/903 | 173 / 0 | 0 / 0 | 0/249 | 0/128 |

For example, 30° HH had no changes wrong by more than 3 dB, but PO ranked only 479/903 correctly. A small absolute error can still reverse a small difference. The independent UT computation got 179 of the 249 PO-selected 30° VV signs right.

| VV sector by center | Single threshold | Single correct | 30° threshold | 30° correct |
|---|---:|---:|---:|---:|
| Nose, 0–45° | 3 dB | 20/76 | 2 dB | 0/41 |
| Side, >45° and <135° | 1 dB | 86/259 | 1 dB | 0/100 |
| Tail, 135–180° | 2 dB | 66/165 | 1 dB | 0/108 |

Keep a sample when the magnitude of the PO change is at least the threshold. The 30° selections occupy 118–152° at 2.58 GHz, 20–25.5° and 117–146° at 5.12 GHz, and 24–38°, 45.5–46°, 117–130.5° and 137.5–162° at 7 GHz. As an additional check, [six windows per frequency with disjoint interiors](fixed_30.csv) selected only two of 18 VV changes. Both were wrong. This last check was added after seeing the results.

## A reversal with two measurements

At 7 GHz, 147° azimuth, 0° elevation, VV, the closed and open measurements were −33.360 and −30.918 dBsm, 16.596 and 13.379 dB down. PO gave −36.774 and −53.849 dBsm. Measured change +2.442 dB, second physical scale +2.806 dB, UT calculation +3.328 dB. PO predicted −17.075 dB, a signed error of −19.517 dB.

At the same frequency, a 30° window centered at 151.5° gave −34.384 and −32.439 dBsm measured, 15.311 and 11.974 dB down. PO gave −33.367 and −36.619 dBsm. The measured change was +1.945 dB, the second scale +1.861 and UT +2.523. PO gave −3.252 dB, a signed error of −5.196 dB. The 0.084 dB spread between physical scale changes is an empirical check. No per-angle uncertainty bound is supplied.

| Single-look depth, larger of the two | VV misses | HH misses |
|---|---:|---:|
| 0 to <10 dB | 24/203 | 85/452 |
| 10 to <20 dB | 207/543 | 109/422 |
| 20 to <30 dB | 205/294 | 118/191 |
| 30 to <40 dB | 23/32 | 11/16 |
| 40 to <50 dB | 11/11 | 2/2 |

[2.58 GHz](pair_2.58.png) · [5.12 GHz](pair_5.12.png) · [7 GHz](pair_7.png) · [Every comparison](comparisons.csv.gz) · [Depth](depth.csv) · [Sectors](sectors.csv) · [By predicted size](predicted.csv) · [By measured size](measured.csv) · [By frequency](by_frequency.csv)

## Data and independent check

UT Austin supplied both the physical measurements and separate ARCHIE-AIM computations outside GRIM. [License](AUSTIN_LICENSE.txt). Codex ran unmodified PO, at c7edff98, with automatic bounces on AA meshes of [10,404 closed triangles](../../PO_REVIEW_2/R5_aircraft/README.md) and [12,236 open triangles](../R4/README.md). Both use 0°–180° by 0.5°, elevation 0°, VV and HH. The pair differs in length (9.1875 vs 9.0116 in), details and duct geometry. The closed and open solves used different shared sweeps up to 10.25 and 10.24 GHz respectively. Comparing common frequencies preserves any sweep dependence. The comparison cannot isolate a duct effect, certify mesh convergence or generalize to full-size rockets. Thresholds were [frozen before the open PO results](https://github.com/14cole/20261028_GRIM/blob/3a11568/PO_REVIEW_3/R6/protocol.md). The robustness check uses only 5.12 and 7 GHz, requires the same measured sign on both physical scales, and requires the absolute m1 change to exceed the absolute difference between measured changes.

[Independent verification](verify.py) reads [extracted complex PO values and measured angles](vv.npz) instead of the rounded per-look tables. It uses a separate scalar sum of trapezoids. The retained samples at 30° VV and their signs agree with the main results. Using every original 0.25° measurement again gives 0/249. [Check rows](verified.csv). All differences use open minus closed, with signed errors relative to m1.

Recompute from the saved data with `python -B PO_REVIEW_3/R6/evaluate.py && python -B PO_REVIEW_3/R6/verify.py` using NumPy 2, pandas and Matplotlib. The two linked input studies include the solver commands and costs. The optional inputs to verify.py are the closed and open AA.grim files in that order, then the directory with the Austin IVA.zip and IVC.zip data. No application change or replacement threshold is proposed.
