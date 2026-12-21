# GHOST 2D · When selective repair works

21 December 2026 · [Study details](RESULTS.md) · [Timing table](TIMINGS.md) · [Numerical scorecard](audit.csv) · [Reproduction](REPRODUCE.md) · [Dashboard](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration)

**G2D-0036 decision. Keep the current solver and fallback.** Local replacement can save time on a correctly attributed failure. The frozen eight-row check missed faults away from the chosen region. A second approach sampling columns found far more simulated row defects, yet missed the real defect that motivated this work. Neither solves the quiet-row accuracy problem. No new option, default, numerical gate, memory policy or production branch.

## What was actually tested

1. **Blind detection.** The [original plan](PLAN.md) fixed 18 new asymmetric cases, three circular refinements and the previous detector. All passed both operator-row checks in an exhaustive census. The detector used the largest calibration error to choose one leaf. It missed deliberately displaced damage in seven of seven real solves. Changing the placement from a whole row to a single entry creates a separate vulnerability.
2. **Broader screening.** After seeing that weakness, we pinned [a second panel](extension/PLAN.md) of eight new inputs. Each had 1,024 randomly placed single-row faults simulated on the actual fitted lists. Of 7,481 that avoided both ordinary samples, the original rule indicated 69 and the eight-column estimate indicated 7,211. This is an indication rate for a particular 2e−6 error spread over a list row. It is not a rate of successful repairs. The column check spends the same 8N coefficient positions on screening and up to 8N more on full-row confirmation. Two one-entry faults intentionally placed outside both samples escaped, with errors up to 7.52e−5.
3. **Bounded paired replacement.** Both channels must match in layout, ownership and sample state. Require one attributed list and reserve the new storage before releasing anything. Recheck the trigger, calibration, two fresh holdouts, integrity and the original sample. Six denials preserved the original operators. Five compound challenges fell back to tiles. All 22 completed paired repairs cleared the operator census. Nine passed every dense test. The remaining 13 ran on cases that already missed at least one target. A narrow-gap result worsened from 307 to 313 field misses.
4. **End-to-end cost.** 48 fresh one-thread processes in three orderings on two asymmetric geometries. See [timings](TIMINGS.md) for ranges, storage, stages, queries, ranks, comparison arms and numerical misses. No inference about whole-sweep throughput or desktop speed.

### Same induced defect, three treatments

| Geometry | Row check then tiles | Row check then repair | Column check then repair | Dense field misses, tiles / repairs |
|---|---:|---:|---:|---:|
| Lobed inclusion | 8.08 s | 6.45 s | 6.64 s | 0 / 28 |
| Two separated bodies | 6.45 s | 5.74 s | 5.32 s | 0 / 0 |

Medians of three fresh processes per arm. All 48 timing digests matched their audited runs exactly. On the two-body case the column strategy cut 17.6% off the induced recovery time while raising peak RSS from 166.7 to 180.0 MiB. On the lobed case it cut 17.9% but missed the residual and field targets that fallback met. Adding a supplemental check to a solve without injected damage raised the measured median times by 3.6–7.6%. Short runs and one Linux host limit the precision of those estimates.

## Historical positive control

[Previous results](https://github.com/14cole/20261028_GRIM/blob/19b0bc12f9485e7c6d1a797e7402960333d970a6/followup/README.md) · [Row replay](extension/air-rows.json) · [Column replay](extension/air-columns.json)

On the 22,794-unknown airfoil at 8 GHz, two threads and validation draw 777, both original samples passed. The eight targeted rows reached 1.83e−11 VV and 2.01e−11 HH. They triggered a joint repair at node 140. The fields matched the prior paired repair exactly. Relative to the unchanged passing compressed control the differences were 2.16e−12 VV and 3.71e−12 HH. The column screen reached only 3.31e−12, selected no rows and returned the unchanged control fields. The previous 99.06% calculation was conditional on this particular passing control and leaf, and cannot be extrapolated. No new full-size dense reference was computed.

## Numerical decision

Only **17 of 29** undamaged controls passed all independent numerical targets, although every product gate and operator census passed. Across 20,938 solution columns there were 186 physical and 5,163 equilibrated backward-error misses and 1,525 field misses. These sets overlap. The operator-difference contribution alone exceeded the equilibrated target on 5,159 columns. Check the scaling and material interfaces in the original fit before pursuing a more aggressive recovery policy. On the cylinder the dense and repaired solutions converged at the same rate to the independent series. The proposed phase and magnitude goals were met on these clean samples. There were no samples below −80 dB and those goals remain experimental.

**Next test.** An independent reviewer should challenge the error model with naturally failing assemblies from other geometry families, with cancellation and isolated coefficient faults, and test the actual field effect of replacing blocks. Keep threshold, condition, integrity, and memory requirements. Production consideration requires an accurate outcome when normal fallback would have passed, including on the lobed and high-contrast counterexamples.
