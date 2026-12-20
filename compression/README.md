# G2D-0012 · Why nearby meshes diverge

**Keep this in research.** The three contrast-400 meshes passed all nine revised fits, 6,498 of 6,498 columns. Two meshes became much cheaper. The already efficient middle mesh needed additional work to meet the field target. The method has limited margin, changes a calibration denominator and has only been tested on a small geometry family.

[Reproduction](REPLAY.md) · [Coverage across 26 layouts](data/coverage.csv) · [Assembly traces](data/traces.csv) · [Core and shell model](shell.py) · [Previous controls](https://github.com/14cole/20261028_GRIM/tree/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af) · [Independent comparison](https://github.com/14cole/20261028_GRIM/blob/89117aabd2e957b0a8d5efd07529690b57977ee7/audits/claude-2026-12-20/ghost-2d-g2d-0008v2-0010-review/results/interface_cells.csv)

## What changes

Use the G2D-0010 Linux controls A and C on [pinned main](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) with the same two experimental overlays. Both use weighted fitting. C also evaluates eligible well-separated flux interactions directly. This is a comparison inside that research method. It does not estimate gains on the shipping default.

1. The exact calibration sample starts with one midpoint per leaf. A spatial bisection can line up all those midpoints with the same member of each coincident density pair. The 64 samples on the 2,208 and 2,400 meshes missed two of four equation blocks. The first operator’s weighted calibration maximum was 0.03044 and 0.02802, respectively. With all four groups represented it was 56.92 and 56.87. This scale sets the absolute allowance for the low-rank fit. A small scale can force repeated sampling down to roundoff and raise the rank used to predict the next level.
2. The probe moves every other midpoint one place earlier in its leaf. [The guard](coverage_fit.py) takes the alternative only when it increases the number of represented density blocks. All 26 actual layouts kept the leaf count. Seventeen gained coverage. Nine already covered all four blocks and a blind shift would have lost two, including 2,352 sides. This is a count of distinct blocks, with no per-block quota. Coverage of tiny or unequal interfaces remains unproved. When the leaf count exceeds the sample cap the guarded probe leaves the original policy intact.
3. On the three central meshes, the actual guard selects exactly the shift tested by the nine main runs. An internal allowance multiplier of 0.25 tightens both the cross approximation and final truncation budgets for the paired lists. There are no extra calibration queries. Solver acceptance thresholds stay fixed. The normalized operator check uses the changed calibration scale, so passing it alone does not validate the new fit. We recomputed every delivered column against dense LU.

## Rank and cost

P1, 1 GHz, 361 angles × VV and HH, fixed order, shell permittivity 3.4−0.08i, displaced elliptical core permittivity 400, one thread. Each column below compares the same geometry and fit seed 28. Counts are millions of oracle coefficient evaluations, including repeated evaluations, counted once for the shared pair. Storage sums the two operators. The original C rows use the independent prior study for the two expensive meshes and a fresh repeat for the middle mesh. This table is a work comparison across runs. Shared-host times do not establish a speedup.

| Sides per loop | Unknowns | Original → revised requests | Max operator rank | Retained MiB | Worst revised field, seeds 28–30 |
|---:|---:|---:|---:|---:|---:|
| [2,208](data/low/comparisons.csv) | 8,832 | 89.90 → 20.60 (−77.1%) | 253 → 49 | 769 → 412 | 8.40e−11 |
| [2,304](data/mid/comparisons.csv) | 9,216 | 19.95 → 21.66 (+8.6%) | 47 → 50 | 428 → 438 | 7.08e−11 |
| [2,400](data/high/comparisons.csv) | 9,600 | 100.55 → 22.27 (−77.9%) | 298 → 49 | 689 → 464 | 6.87e−11 |

The old weak-form A builds used the exact shortcut on 88 of 112 lists at both extremes, with rank guesses as high as 341 and 367. Exact here includes a full queried list that can subsequently be compressed by SVD. The other 24 lists required up to ten fitting passes. The initial calibration check passed, then independent row validation rejected A at 2.70e−10 and 3.09e−10 scaled error against 1e−11. The traces stop there, without timing fallback. After the shift alone A used 25 and 24 exact lists and passed both dense audits, but reached ranks 288 and 313 and used 830 and 999 MiB. Revised C used zero exact shortcuts on all nine builds. Each build used 112 cross fits, with at most four passes per list.

## HH accuracy and limits

The 9,216-unknown control reproduced 43 HH misses and a worst error of 1.212e−10 at 345°. Its peak equilibrated HH operator-difference contribution was 1.458e−13, against 6.421e−15 for the retained solve. At seed 28 after treatment these were 1.796e−14 and 6.384e−15. The change mainly reduces the operator term. A solve-only correction is unlikely to remove this error. See [per-channel details](data/mid/details.csv). This is evidence on these systems, without a general forward-error bound.

The [2 × 2 comparison](data/factors/factorial.csv) at 2,304 sides separates both changes using seed 28 and the same stored dense fields. The guarded shift alone produced bit-identical fields to the original, including the 43 misses. Using the quarter allowance with or without the shift produced identical fields to mid-b28, with zero misses. The three additional runs compared fields only. Full dense residuals are reported for the original and mid-b28.

The labels low-base and high-base mean C with the shift alone, whereas mid-base is unshifted C. At 2,400 sides shifting alone creates 69 HH misses despite passing both residual checks. The b28, b29 and b30 rows combine the shift with the tighter fit. Maximum physical error over those nine cells was 1.002e−14 and maximum equilibrated error 1.900e−13, both below 1e−12. Worst complex field error was 8.405e−11 of the corresponding dense channel peak, only a factor 1.19 inside 1e−10. Estimated condition reached 950,856. No stronger production conclusion follows.

Worst magnitude and wrapped phase differences were 6.53e−9 dB and 2.90e−8 degrees or less on those nine cells. Minimum reference field magnitude was 0.0686 of channel peak. No deep-null evidence is implied. The 1e−5 dB and degree goals remain experimental.

## Physical checks

The concentric shell control compares against a circular Fourier–Bessel solution, with two series truncations and an independent linear solve for the modal coefficients. At [384](data/ring384/comparisons.csv), [768](data/ring768/comparisons.csv) and [1,536](data/ring1536/comparisons.csv) sides, revised relative field errors were 3.323e−4, 8.290e−5 and 2.070e−5. Dense and original C show the same second-order trend. The numerical differences are much smaller than the polygon error. This checks physical convergence on one smooth family only. For the displaced core the reference is the same discrete equations.

The [2:1 offset ellipse](data/slim/comparisons.csv) with contrast 100 passed in both cases. Field error decreased from 5.76e−12 to 3.27e−12. Queries grew from 13.25 to 13.39 million and storage from 312.9 to 317.7 MiB. This is a cost control. Test more shapes before any implementation. No new reciprocity, energy, resonance, Windows, higher-order, deep-null or independent asymmetric continuum validation here.
