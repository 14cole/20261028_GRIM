# R2 · Five trials applied together

**The five in-memory trials passed 13 of 15 original acceptance tests, but the worst rigid-turn discrepancy grew from 9.615 to 14.427 dB.** The stock run reproduced all eight failures and passed all seven controls.

[Every stock and trial level](paired.csv) · [Trial test outcomes](observations.json) · [Stock](../evidence/observations.json) · [Depth counts](depth.csv) · [Timing and selection notifications](diagnostic.json)

## What ran

The [external replay](check.py) starts a clean process for each run and uses the unchanged [R2 test code, meshes, axes and acceptance criteria](../README.md). The second process applies both [frequency trials](../../R5/README.md), the [outline and strip trials](../../R7/README.md) and the [five-slot guard](../../R8/README.md). These five alter application behavior in memory only. The [R9 transformations](../../R9/README.md) are separate input experiments and are excluded. The controls are due to Codex, external to GRIM. A physically unchanged look has zero expected change, with no independent estimate of the absolute RCS here.

| Check | Stock | Five trials |
|---|---|---|
| Joint, add another frequency | Max 5.585 dB | 0 at recorded precision |
| Mixed metal and coating file | Max 0.009591 dB | 0 at recorded precision |
| Two outline radii | Both wrong by over 100% | Both inside 1% |
| Right-angle tips | 3 missing | All present |
| Sixth selection | Displaced first | Retained first five |
| Mirror | 1/12 over 3 dB | 0/12 |
| Turn | 2/12 over 3 dB | 2/12 |
| Diagonal flip | 4/22 over 3 dB | 4/22 |
| Seven controls | 7 passed | 7 passed |

For the six-file path the test adapter returned two rejections for box 6 to the caller. The first five files arrived in Plotting. This is a guard experiment without a user-facing notification. On the 238 paired field samples, 10 over 3 dB became six, with three joint recoveries and one mirror recovery. No new over-3 dB case appeared. Of the six left, one was 20 to <30 dB down, four were 40 to <50 and one was 50 to <60. Depth is below the base peak over the sampled azimuths for the same test, frequency, elevation and polarization.

## Why a better test count is insufficient

Case 39 has 840 triangles and four solids. At 10 GHz, 79.5°/13° VV, stock gave −49.166 dBsm at 44.481 dB down. Turning both the mesh and radar by 33° gave −39.551 (+9.615). Mirroring instead gave −55.991 (−6.825).

With the trials the base moved to −53.166 dBsm at 48.181 down. The turned level was −38.739 (+14.427). The mirrored one was −55.546 (−2.380). **The strip rule alone reproduced every one of these trial base, turn and mirror levels**, including all 12 VV and HH samples per transformation to within 10⁻⁹ dB. The change that restored the physical edge moved the base much more than either alternate level. Passing one mirror test gives no reason to close the transform issue. The unchanged 3,664-face diagonal check still reaches +6.632 dB.

![Trial motion checks](motion.png)

![Trial independent frequency checks](frequency.png)

## Repeat

Use `python -B PO_REVIEW_3/R2/combined/check.py` with pandas and the R2 dependencies at the review root. Success means the experiment reproduced exactly the expected status sets, including the two remaining strict failures. The standalone [acceptance command](../README.md) continues to fail on stock. The checks took 35.32 s for stock and 25.26 s for the trial on the shared host. The trial process including charts reached 340.8 MiB before the isolated strip replay. This single timing comparison cannot establish a speedup.
