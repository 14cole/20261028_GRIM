# Why the weighted airfoil used 313 MiB more at 6 GHz

[Report](README.md) · [Ledger for all ten frequencies](tables/list-storage.md) · [Assembly trace](results/interaction_lists/waves.csv.gz) · [Validation script](scripts/verify_lists.py)

**The increase is in retained operator data.** The geometry, interaction partition, inverse storage and angle request match. A higher rank estimate changes how the existing H-matrix assembly evaluates a group of far interactions. Many of the directly evaluated lists exceed the size allowed for a local SVD, so their coefficients remain dense. This effect is independent of how many rows the subsequent angular QR can skip.

## First observation

Original airfoil, P1, 6 GHz, 17,060 unknowns, 0° through 360°, both channels, four threads. Four alternating pairs comparing standard ordinary with weighted support all increased resident peaks. The standard peaks span 1,651–1,656 MiB. The weighted peaks span 1,967–1,970 MiB. Arm medians are 1,653.9 and 1,967.2 MiB, a paired change of +18.91%. Time does not scale in proportion to that increase. Median paired solver time changed by −0.67% in the first comparison, with appreciable variation in both arms.

The independent numerical runs at fixed support QR reproduce the storage difference. Switching QR within each fit leaves the retained storage unchanged. Here is the breakdown in MiB across both polarizations. Numbers are rounded for display.

| Component | Standard | Weighted | Difference |
|---|---:|---:|---:|
| True near interactions | 269.89 | 269.89 | 0 |
| Far lists retained densely | 8.67 | 323.68 | +315.01 |
| Factored far lists | 371.23 | 369.12 | −2.12 |
| Remaining operator data | 70.10 | 70.10 | 0 |
| **Total operator** | **719.89** | **1,032.77** | **+312.89** |
| Final inverses | 396.78 | 396.78 | 0 |

The reported `near_bytes` includes both near interactions and dense far lists. Reading that field alone would misidentify the reason. Geometry coefficient requests increased from 47,595,392 to 60,498,087. Maximum operator rank changed from 68 to 74. Maximum inverse rank stayed at 113. All four original fit/QR arms passed their independent dense comparisons. A clean frequency sweep has a different high-water mark from a standalone process at 6 GHz.

## Reconstruction of the decision

The [pinned assembly routine](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py#L885-L1099) evaluates far-interaction lists from the finest level toward the root. Each list has `m` target rows and `w` source columns. At each level the first eight selected lists help estimate the rank of the remaining lists. There are two distinct decisions.

1. A list with `m × w ≤ 1,048,576` goes directly to an exact evaluation if the rank estimate `g` satisfies `g × (m + w) ≥ 0.5 × m × w`. Otherwise the solver uses cross approximation. Only the cross path supplies a calibration rank.
2. For the direct route, the [local SVD](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py#L501-L521) requires at most 262,144 entries and a shorter dimension of at most 320. Larger lists retain exact coefficients. Eligible lists also remain dense if the compression does not save storage or is unsuccessful.

At 6 GHz the finest level has 127 lists. Its maximum measured joint rank increases from 68 to 74. That produces starting estimates of `floor(1.5 × 68) + 8 = 110` and `floor(1.5 × 74) + 8 = 119` for level 6. All dimensions and source indices match between fits.

| Level 6 observation | Standard | Weighted |
|---|---:|---:|
| Starting estimate | 110 | 119 |
| Pilot lists using cross approximation | 4 of 8 | 0 of 8 |
| Highest measured pilot rank | 35 | No measurement |
| Estimate used on the other 56 lists | 46 | 119 |
| Cross / direct SVD / exact lists per channel | 60 / 3 / 1 | 1 / 31 / 32 |
| Coefficient requests at this level, both targets served together | 6,702,976 | 16,809,197 |

For example, pilot cluster 100 has 266 × 1,332 entries. The right side of the direct-evaluation inequality is 177,156. With estimate 110 the left side is 175,780, so the standard fit takes the cross path and returns calibration rank 29. With estimate 119 the left side rises to 190,162. The weighted fit takes the direct path. Its 354,312 entries exceed the local SVD cap. The same type of transition occurs at all four pilots that supplied calibration ranks under standard fitting. Consequently the weighted estimate cannot be revised until after the rest of that level.

The 32 exact weighted lists at this level each have 283,556–568,977 entries. The extra **62 polarization-specific blocks** changing from cross to exact storage account for a net **267.19 MiB, or 85.4% of the total operator increase**. Lists that remain on the cross path add 42.10 MiB. Changes from cross to direct SVD add 3.20 MiB, and lists staying on direct SVD add 0.39 MiB. The net effect of switching a list includes the memory of the low-rank factors it replaces, which is why it is smaller than the gross change in dense bytes.

[Actual rank estimates](results/interaction_lists/levels.csv) · [Matched routes](results/interaction_lists/changes.csv) · [Per-polarization bytes](results/interaction_lists/storage.csv)

## Smallest angular request that reproduces the increase

Hold the original 6 GHz mesh and material fixed and request **0° only**, VV and HH, with the support switch enabled. The solver accepts the one-angle request and invokes QR zero times. Each thread budget has its own new dense assembly and LU. All eight delivered columns meet all three limits, even with each field normalized by the magnitude of its own single direction. The worst such field error is 1.47e−11 on standard VV.

| Quantity | Standard | Weighted |
|---|---:|---:|
| Shared requested coefficients | 47,595,392 | 60,498,087 |
| Shared queries | 1,889 | 1,471 |
| Max VV / HH operator ranks | 68 / 64 | 74 / 71 |
| Dense far lists VV / HH | 1 / 1 | 32 / 32 |
| Retained operator, MiB | 719.886 | 1,032.774 |
| One-thread working set / commit, MiB | 1,133.59 / 1,182.97 | 1,449.11 / 1,496.44 |
| Four-thread working set / commit, MiB | 1,146.93 / 1,571.82 | 1,463.10 / 1,886.62 |

The retained byte counts, ranks, query counts and requested coefficients agree with the corresponding 361-direction solve at each thread budget. More coefficients were requested in fewer queries. This one-angle experiment isolates assembly from angular compression. Its peaks are individual instrumented observations. Use the fresh-process comparisons for performance estimates.

[Short manifest](subsets/footprint.json) · [Channel counts and bytes](results/subsets/factors.csv) · [Peaks](results/subsets/runs.csv) · [All errors](results/subsets/accuracy.csv)

## How far this transfers

Weighted fitting saves 9.09 MiB at 5 GHz and costs 49.20 MiB at 7 GHz. At 9 GHz it costs 64.61 MiB, including 39.44 MiB from the same change to exact storage. At 10 GHz the 87.42 MiB increase has a different composition. Lists that stay on the cross path contribute 66.47 MiB. The maximum charge for a complete sweep can therefore come from a different frequency than the largest relative regression.

The `coatLarge` comparison has no dense-far change under either improved fit at either budget. All 112 polarization-specific lists stay on the cross path. The standard-to-weighted storage change is +3.90 MiB. The standard-to-tight change is +29.22 MiB. A model based only on maximum rank, frequency or a geometry label would miss the differences in routes.

## Verification and recommendation

Twenty-six separate instrumented calls retraced 9,808 polarization-specific far lists and 128 calibration levels. Each matched its earlier dense-audited capture in mesh, RHS, solution, retained residual values and complex field. The [offline verifier](scripts/verify_lists.py) derives both pilot waves from the ordered list data and recomputes the rank guesses, direct-evaluation decisions, retained sizes and routing totals. The initial two empty diagnostic traces caused by a wrapper mismatch were rejected. Both 6 GHz fits were repeated with the corrected observer and an explicit completeness assertion. None of these diagnostics contributes to the cost estimates.

**Next experiment for the facilitator** — evaluate how the rank estimate behaves when every pilot bypasses calibration. Compare predicted and measured storage and coefficient work, including temporary workspace and both polarizations. Any candidate must retain the same checks and be validated for accuracy and resource limits on held-out inputs. Dense lists preserve their exact entries and can improve accuracy. None of the reported savings would follow automatically from suppressing that choice. This study leaves the 1,024 cluster cutoff, SVD caps, admission criteria and memory forecasts unchanged.
