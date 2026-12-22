# GHOST 2D · Windows review of near and far assembly

**G2D-0062 revision 2 · 22 December 2026 · Recommendation to Cloud — revise before integration.**

The far change cleared the Windows failures on four geometries and reduced the errors on two others. It still left **961 equilibrated misses and 182 field misses** on the two finer concentric cases. All 182 field misses also failed the equilibrated check. Adding the near routines kept exactly the same failing angles as far alone. Keep the existing defaults, numerical limits, memory forecasts and scaling holds.

[Assignment](https://github.com/14cole/20261028_GRIM/blob/d16d50d867dd887397765ff80aa512428cdf514f/orchestration/assignments/G2D-0062-v002.json) · [Release](https://github.com/14cole/20261028_GRIM/blob/d16d50d867dd887397765ff80aa512428cdf514f/orchestration/progress/cloud/G2D-0061-v001-005.json) · [Frozen source](https://github.com/14cole/20261028_GRIM/blob/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061/WINDOWS.md) · [Linux results](https://github.com/14cole/20261028_GRIM/blob/5aa32d4d181a01993391be775c2f17a8edee072b/research/g2d-0061/README.md) · [Diagnostics](DIAGNOSTICS.md) · [Reproduce](REPRODUCE.md) · [Run log](LOG.md) · [Checksums](SHA256SUMS)

## What reproduced

Each cell gives **equilibrated misses / complex field misses** out of 722 delivered columns for that method. The physical check passed throughout. The six four-thread rechecks reproduced all one-thread pass/fail decisions down to the angle. The two passing controls ran once at one thread. Linked case names open the one-thread failing columns.

| Case | GHz | Unknowns | Stock | Near | Far | Both | Four threads |
|---|---:|---:|---:|---:|---:|---:|---|
| notch | 2.10 | 1,744 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | — |
| insert | 0.95 | 1,808 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | — |
| [ecc](results/misses/t1-ecc.csv) | 1.34 | 1,510 | 361 / 0 | 361 / 0 | 0 / 0 | 0 / 0 | [Same](results/misses/t4-ecc.csv) |
| [loss](results/misses/t1-loss.csv) | 0.82 | 1,510 | 82 / 0 | 82 / 0 | 0 / 0 | 0 / 0 | [Same](results/misses/t4-loss.csv) |
| [cyl384](results/misses/t1-cyl384.csv) | 1.00 | 1,536 | 181 / 0 | 181 / 0 | 0 / 0 | 0 / 0 | [Same](results/misses/t4-cyl384.csv) |
| [cyl768](results/misses/t1-cyl768.csv) | 1.00 | 3,072 | 722 / 56 | 722 / 56 | **361 / 0** | **361 / 0** | [Same](results/misses/t4-cyl768.csv) |
| [extreme](results/misses/t1-extreme.csv) | 1.00 | 3,072 | 722 / 575 | 722 / 575 | **600 / 182** | **600 / 182** | [Same](results/misses/t4-extreme.csv) |
| [pebbles](results/misses/t1-pebbles.csv) | 6.35 | 4,082 | 0 / 3 | 0 / 3 | 0 / 0 | 0 / 0 | [Same](results/misses/t4-pebbles.csv) |
| One-thread total per method | | 5,776 columns | 2,068 / 634 | 2,068 / 634 | 961 / 182 | 961 / 182 | |

Counts overlap. Stock and near each missed at least one limit on 2,071 distinct one-thread columns. Far and both each missed on 961. **No variant introduced a new failing angle relative to matched Windows stock** on any of the three limits. Small regressions in error magnitude and retained storage are in [Diagnostics](DIAGNOSTICS.md).

Each of 14 case and thread combinations used four fresh compressed runs and one fresh stock dense LU reference. That gave **40,432 compressed columns** across 70 processes. Within each comparison, the mesh, scene and RHS matched. The independent replay of every physical and equilibrated residual changed zero decisions. Each channel used 0°–360° inclusive in 256 + 105 columns. Limits stayed at 1e−12 for each backward error and 1e−10 of each dense channel peak for complex field difference.

## What still fails and why

- **cyl768, core relative permittivity 100.** Every combined VV column failed the equilibrated check. Peak 3.935e−12. The error from the far blocks alone exceeded 1e−12 on every one. The field passed.
- **extreme, same Windows mesh with core 400.** Combined missed all 361 VV and 239 HH equilibrated checks. Peak 4.486e−11 at VV 34°. The 182 VV field misses span 0°–33°, 95°–183°, 253°–306° and 356°–360°. Peak 2.149e−10 at 279°. The far approximation and the retained solve each contributed materially to VV. Correcting only the retained solve leaves a large operator error on the observed solution.
- **Sampling.** All solver quality and sampled gates passed. Even on the 64 exact validation rows, the reported row-relative diagnostic stayed below 1e−11 on combined `extreme` HH. On other systems that passed the full checks it exceeded that value. Do not use that diagnostic alone to decide whether to accept a result.

## Review handoff

1. Keep the near path separable for further review. No new misses appeared, and its contribution to the equilibrated operator error peaked at 3.55e−16 or less. This single-seed P1 diagnostic cannot qualify other geometries, orders or deployments.
2. Prioritize accuracy on weak rows in the far representation. Use the two 3,072-unknown inputs as paired counterexamples. For the higher contrast, examine the retained VV solve separately. Check any revision against full-row dense errors **and** complex fields, including `pebbles` where field alone failed.
3. Keep broad performance work on hold. All costs include observation or auditing. No timing comparison supports a release decision here.

The Linux combined failure counts reproduced. Five of eight [mesh digests](results/meshes.csv) differed across platforms. The Linux near-only HH miss at 241° on `pebbles` did not recur. No claim of cross-platform bitwise equivalence is made. Two local observer checks stopped after successful child exits. Both originals are preserved and explained in the [log](LOG.md). The private near DLLs used existing MSYS2 UCRT64 GCC 16.2.0. No installation, product edit, threshold change or deployment was required.

[Windows and Linux by case](results/comparison.csv) · [Channel maxima and exact angles](results/channels.csv) · [Batch audits](results/batch-audit.csv) · [Thread comparisons](results/thread-check.csv) · [Run costs](results/runs.csv) · [Resource checks](results/resources.csv) · [Provenance](results/provenance.json)
