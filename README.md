# G2D-0065 · Windows validation of G2D-0063

**22 December 2026 · Research evidence for Cloud review · Windows owner**

**Recommendation — retain the accuracy work for independent review and keep production settings unchanged.** The candidate cleared all targeted hierarchical failures on this Windows machine. The standard tiled recovery can still return an inaccurate answer on the high-contrast cylinder. Its separately checked alternative passed here but consumed about the storage of two dense matrices. Timing shows a small typical cost and no basis for a lower forecast.

[Accuracy](ACCURACY.md) · [Recovery](RECOVERY.md) · [Cost](COST.md) · [Physics](PHYSICS.md) · [Reproduce](REPRODUCE.md) · [Data definitions](DATA.md) · [Research log](LOG.md) · [Checksums](SHA256SUMS)

## What the desktop established

The sample covers 20 cases, 361 monostatic angles (0°–360°), VV and HH, identical meshes within a comparison, 256 + 105 columns per channel and one or four threads. Every ordinary configuration was checked against fresh stock dense LU on all original equations. Independent full-row replay preserved every threshold decision. Counts below are **per thread budget**. The failing angles were identical across budgets. Criteria can overlap.

| Implementation | Columns | Physical misses | Equilibrated misses | Complex-field misses | Columns failing any limit |
|---|---:|---:|---:|---:|---:|
| Stock compressed | 14,440 | 0 | 4,494 | 1,425 | 4,497 |
| Frozen G2D-0061 | 14,440 | 0 | 1,683 | 727 | 1,683 |
| G2D-0063 | 14,440 | 0 | 0 | 0 | 0 |

The candidate passed **all 28,880 ordinary columns** across the two budgets. Peak physical, equilibrated and channel-peak-normalized complex discrepancies were 2.62e-14, 5.42e-13 and 7.08e-11. The limits remain 1e−12, 1e−12 and 1e−10 respectively. The closest field result was `ecc` VV at 183°. In the 42 comparable historical control deliveries, all fields, RHS blocks and solution blocks matched the previous Windows evidence exactly.

* The previous `extreme` failure had 600 equilibrated and 182 field misses per budget. Both the retained solve and the operator approximation contributed. The candidate cleared them. It also cleared 361 equilibrated misses on `cyl768` and frozen failures on `xfer_skew` and `xfer_p2`.
* On forced `extreme` tiles, the bare and solve-only variants missed every VV angle at both budgets. Their internal checks could pass despite the operator error. The checked variant passed all 5,776 columns over four cases and two budgets, at 288.84 MiB retained on `extreme`. This equals two 3,072 × 3,072 complex128 matrices plus about 0.84 MiB.
* The 28 injected scenarios had 12 expected stops and 16 deliveries. All 11,552 returned columns passed. A separate bistatic test exposed 40 frozen equilibrated misses and 294 VV field samples over limit on `extreme`. The candidate cleared them. The cylinder series confirms that mesh discretization still limits physical accuracy.
* Two observer interruptions and one dense memory refusal are retained. A stock disk residual plan completed the second large reference within the same budget. The P2 case used stock near-field handling with the proxy active. Cross-platform mesh digests differ for several generated geometries. See [limitations and chronology](LOG.md).

## Cost

Three adjacent fresh-process pairs per case and thread count, alternating order, six representative cases. Values are medians of case-level paired percentage changes. Positive means higher cost. Every timing run matched its corresponding instrumented field digest. Assembly rose about 4% at each budget. The P2 transfer and both circular failure cases accounted for most of the added wall time.

| Budget | Pairs | Solver wall | CPU | Peak private commit | Peak working set |
|---|---|---|---|---|---|
| 1 thread | 18 | +3.07% | +2.43% | +0.58% | +0.58% |
| 4 threads | 18 | +2.06% | +1.36% | +0.34% | +1.12% |

Both larger automatic cases selected CPU hierarchical compression. A single timing pair per mesh is descriptive only. Four separate dense reference processes covered the two channels on both cases. Both research builds passed every large comparison.

| Case | N | Frozen q | Candidate q | Candidate field | Solver Δ | H Δ MiB |
|---|---|---|---|---|---|---|
| wideinsert_16_2.5 | 12654 | 7.4e-13 | 3.85e-15 | 1.26e-11 | +11.14% | +34.84 |
| wideember_8.2_2 | 13120 | 8.83e-14 | 8.83e-14 | 1.08e-12 | +0.72% | +0.00 |

The large nested comparison substantially improved the equilibrated margin and also cost time and memory. The larger `wideember` comparison returned identical fields in both builds. Retained operator storage, inverse storage, working set, process commitment and elapsed time measure different resources. See [the cost analysis](COST.md) before interpreting a single number.

## Decision and next review

1. Keep the weak-row fit and retained correction together as a research candidate for high contrast. Independently stress changes in active rows, conductor interactions, projection mode and nontraining material and mesh families. This combined comparison cannot isolate every effect of the separate memory edits.
2. Treat tiled recovery as a distinct unresolved issue. Require resource admission before falling back. Explore how to protect weak rows without keeping whole tiles dense. Preserve cancellation, integrity failures and explicit refusal when no accurate path fits.
3. Keep production dispatch, limits, cutoff, defaults and memory forecasts unchanged. The paired evidence gives no broad speed or peak-memory benefit. Maintain the separate PR 79 and G2D-0006 holds. The evidence does not evaluate later research branches.

## Provenance and handoff

| Input | Immutable revision |
|---|---|
| [Assignment v1](https://github.com/14cole/20261028_GRIM/blob/9169d16cba261c9c0ec83c371eca8694b92b5bf1/orchestration/assignments/G2D-0065-v001.json) | `9169d16cba261c9c0ec83c371eca8694b92b5bf1` |
| [Stock main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) | `9031e3af37857db4cd78c330b57722d0f03885a4` |
| [Frozen kit](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061) | `2285e103038fd2445e56b25652d153ebfe453f50` |
| [G2D-0063 kit](https://github.com/14cole/20261028_GRIM/tree/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063) | `53fc0fd3f09dfef2336a00cf64a771f64c072363` |
| [Prior Windows evidence](https://github.com/14cole/20261028_GRIM/blob/c7ab5d28772b40f2caa03c9a063d56078063494b/README.md) | `c7ab5d28772b40f2caa03c9a063d56078063494b` |

Start with [cases](results/cases.csv), [all misses](results/misses.csv), [per-angle values](results/angles), [scene inputs](results/scenes), [paired timings](results/pairs.csv) and [resource logs](results/resources.csv). [Platform and toolchain](results/platform.json) pins the native build. Full local evidence and raw failures are retained. The evidence branch contains no solver or default edits. No product branch, PR, prior evidence or other role's records were modified.
