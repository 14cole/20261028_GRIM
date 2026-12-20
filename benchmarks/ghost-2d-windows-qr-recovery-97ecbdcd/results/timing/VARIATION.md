# Airfoil timing variation

These are descriptive checks following an observed timing shift. Both halves include each fit and budget with all three solvers. Early means repeats 1–3. Late means repeats 4–6. The order of the three arms was varied each time. A single aggregate median can fall between these two ranges, especially at four threads. All six repeats contribute to every main median.

The automatic screen flags a process when its time differs by over 10% from the median of the other repeats with the same solver, fit and thread budget. When three runs are faster and three slower, omitting one leaves a majority from the other group. All six can be flagged. An alert alone establishes neither an external interruption nor an invalid result.

## Early and late medians

All times in seconds. Within a row, both sets of three have the same requested work. CPU is solver CPU time. The assembly change is a signed difference in seconds.

| T | Arm | Early wall | Late wall | Change | Early CPU | Late CPU | Assembly Δ | Factor Δ | Angular Δ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Bs | 628.88 | 610.93 | -2.85% | 624.20 | 605.69 | -13.19 | -1.11 | -1.62 |
| 1 | Bw | 642.96 | 624.02 | -2.95% | 637.31 | 618.84 | -13.44 | -1.17 | -1.88 |
| 1 | Qs | 595.97 | 579.31 | -2.79% | 590.33 | 573.80 | -12.06 | -1.09 | -1.25 |
| 1 | Qw | 608.33 | 591.29 | -2.80% | 603.17 | 586.00 | -12.32 | -1.25 | -1.33 |
| 1 | Rs | 597.33 | 579.77 | -2.94% | 591.91 | 574.66 | -12.66 | -1.19 | -1.47 |
| 1 | Rw | 609.12 | 592.31 | -2.76% | 604.14 | 586.91 | -12.04 | -1.15 | -1.37 |
| 4 | Bs | 495.05 | 435.78 | -11.97% | 899.03 | 755.14 | -44.88 | -1.91 | -6.03 |
| 4 | Bw | 499.94 | 439.63 | -12.06% | 910.78 | 765.09 | -45.55 | -2.07 | -6.05 |
| 4 | Qs | 470.26 | 412.45 | -12.29% | 859.08 | 721.08 | -44.95 | -1.94 | -4.23 |
| 4 | Qw | 474.40 | 416.85 | -12.13% | 867.92 | 728.06 | -44.57 | -2.10 | -4.41 |
| 4 | Rs | 470.81 | 415.97 | -11.65% | 860.50 | 726.62 | -42.79 | -1.78 | -4.08 |
| 4 | Rw | 475.93 | 417.19 | -12.34% | 866.97 | 729.67 | -45.31 | -2.16 | -4.36 |

## Within-repeat paired change

Solver wall time. Negative values favor the second arm. Three pairs per half, six overall. See the [paired timing records](pairs.csv.gz) and [omission sensitivity](order.csv).

| T | Control | Patch | Early | Late | All | Faster |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Bs | Rs | -5.149% | -5.101% | -5.125% | 6 |
| 1 | Bw | Rw | -5.264% | -5.111% | -5.195% | 6 |
| 1 | Qs | Rs | +0.070% | +0.078% | +0.074% | 0 |
| 1 | Qw | Rw | +0.123% | +0.153% | +0.138% | 0 |
| 4 | Bs | Rs | -4.896% | -4.562% | -4.826% | 6 |
| 4 | Bw | Rw | -4.714% | -5.042% | -4.972% | 6 |
| 4 | Qs | Rs | +0.151% | +0.835% | +0.162% | 0 |
| 4 | Qw | Rw | +0.302% | +0.163% | +0.182% | 0 |

## Corroboration

The [work comparison](work.csv) checks backend, mesh size, panels, maximum ranks, solver counters, coefficient queries, storage, budget settings and field digests per arm and frequency. The [per-process activity](activity.csv) includes longest flat CPU intervals, sampled I/O and memory counters. The [trace excerpts](samples.csv.gz) keep one sample per second and additional points surrounding long flat intervals. [Flagged cases](investigated.csv) compare stage times with other repeats. Some timers overlap. Peak CPU frequency, temperature, effective clock per core and operating system scheduler decisions were not measured. The comparison cannot assign the common shift to one of those causes.
