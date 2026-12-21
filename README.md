# G2D-0052 · Does faster panel integration still help at 15,000 unknowns?

**Yes on both repeated Linux workloads.** The closed impedance body finished 6.9% sooner and the two separate impedance strips finished 6.5% sooner. All six pairs favored the candidate. The change reduced assembly time. It gave no convincing memory benefit. Two dielectric workloads have single observations only.

[Shared integration method](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/METHOD.md) · [Earlier eight-family study and limitations](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/README.md) · [Solver](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) · [Frozen cases](scope.txt) · [Reproduction](REPRODUCE.md) · [Checksums](SHA256SUMS)

## What changed

The isolated G2D-0051 library integrates the radial part of eligible linear, straight, shared-endpoint interactions by series. It retains the angular quadrature and all existing fallbacks. This study uses the existing research adapter unchanged. No change to the product, solver selection, sampling policy, threshold, forecast or native release library. The harness holds the validation draws fixed across arms. No combination with other experimental algorithms.

The four non-airfoil cases ran in Automatic with a 3.5 GiB solver allowance per process. All selected the hierarchical CPU backend. Each run used one frequency, P1, 361 angles from 0 through 360 degrees, both polarizations, automatic angular reconstruction and 256 + 105 columns per polarization. The end angles are included in the counts. One thread per process on a shared Linux host. No desktop timings.

## Repeated measurements

[All six pairs](results/timing.json) use fresh processes, alternating arm order, three pairs per geometry. No solution capture during timing. Wall includes launch, imports and diagnostics. GUI and export are excluded. The table gives separate arm medians in seconds and the median of the three paired percentage changes. Different columns can come from different pairs.

| Case | Cold wall, stock → candidate | Wall change | Assembly, stock → candidate | Assembly change | Factorization change | Peak RSS change |
|---|---:|---:|---:|---:|---:|---:|
| Closed impedance | 66.86 → 62.20 | −6.90% | 43.29 → 38.33 | −11.48% | +1.52% | +0.02% |
| Two strips | 72.27 → 67.56 | −6.52% | 51.00 → 45.83 | −10.15% | −0.85% | +1.11% |

Individual wall reductions ranged from 6.56% to 6.97% and 6.01% to 9.57% respectively. Timed digests matched their own diagnostic arm exactly. Other lanes ran concurrently with separate CPU affinity. Repeats vary the execution order, not the random seed. The scope supports a gain on these two workloads. Extrapolating to every material, three-dimensional problems, a complete frequency sweep or the Windows desktop would require further evidence.

## Larger diagnostics

[Capture pairs](results/large.json) are independent of the repeated measurements. These times include recording coefficient vectors. Each row is one stock and one candidate solve. Ranks, requested geometry coefficients, retained operator bytes and solved right-hand-side counts matched between arms. Retained MiB sums channel storage and does not represent peak RAM.

| Case | GHz | Unknowns | Solver seconds | Assembly seconds | Max operator rank | Retained MiB | Field change / channel peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| Closed impedance | 13.1 | 15,263 | 67.56 → 61.76 | 43.76 → 38.30 | 19 | 373.2 | 1.14e-14 |
| Two strips | 16 | 15,220 | 72.87 → 67.56 | 51.50 → 45.82 | 18 | 399.7 | 1.51e-14 |
| Lossy magnetic | 8.2 | 15,486 | 120.37 → 113.86 | 71.86 → 64.00 | 52 | 753.9 | 5.36e-15 |
| Offset two-layer | 3 | 15,000 | 140.32 → 124.41 | 90.88 → 85.50 | 46 | 843.0 | 3.55e-14 |

The offset case includes an unrelated drop in factorization time from 11.92 to 9.07 seconds. Its entire time difference cannot be attributed to the kernel. The [geometry definitions](large.py) preserve the earlier warped shield and apply a separate distortion to strips of two impedances and a magnetic material. The rotated nested dielectric uses 3,750 edges on each interface, with relative permittivities 3.07−0.063i and 9−0.2i.

## Accuracy and physical controls

* **Full size.** All 2,888 paired complex values used the same mesh and excitation. The largest field difference from stock Automatic was 3.56e-14 of channel peak or less. The largest change in any solution vector was 4.89e-13 of that vector's peak or less. The maximum magnitude and phase changes were 1.02e-11 dB and 1.67e-11 degrees. No reference signal was below −80 dB. Both arms passed the solver's strict gates. Shared compression errors can cancel in this comparison.
* **Fresh row checks.** [Method](sample.py) selects one random row in each of 240 strata per channel in original unknown order, with fixed draws separate from release selection. Some overlap is possible. It uses the uncompressed stock coefficient oracle, independently rebuilds the excitations and checks all stored coefficient batches. The diagnostic is the maximum sampled residual divided by the maximum sampled absolute row sum times the solution infinity norm plus the full excitation infinity norm. All 2,888 columns per arm passed this sampled physical check at 1e-12. The worst candidate value was 3.63e-13. It cannot certify full-row physical or equilibrated error. [Shield](results/rows-shield15.json) · [Strips](results/rows-cards.json) · [Magnetic](results/rows-magnetic.json) · [Layers](results/rows-skew3750.json).
* **Same-mesh dense LU.** [Four reduced controls](results/reduced.json) check every row of every returned column against the unmodified dense matrix with direct right-hand sides. Both arms passed all 2,888 comparisons each at the existing 1e-12 physical, 1e-12 equilibrated and 1e-10 peak-relative field limits. The three non-layered controls also reduce frequency, so they do not certify the high-frequency systems. Each audit tuple gives physical maximum, equilibrated maximum, physical misses and equilibrated misses.
* **Discretization.** [Independent boundary source calculation](results/continuous.json) on the smooth two-layer body, using two grids, agreed between grids to 7.22e-15 of peak. Boundary residuals on held-out points were below 2.34e-12. For both kernels the field discrepancy fell from 2.528e-4 to 1.052e-5 at the same 3 GHz after fivefold refinement. The factor of 24 is consistent with second-order convergence for this pair. This is one numerical reference, with no analytic error bound.
* **Reciprocity and power.** [Bistatic dense controls](results/power.json) cover 24 incidences × 360 observations × two polarizations on each reduced case. Across 69,120 complex values the maximum field change was 2.25e-13 of peak or less. The largest reciprocal exchange defect was 1.95e-6 of peak or less on both arms. Mean squared amplitude divided by four times the imaginary forward amplitude ranged from 0.574 to 0.944, consistent with passive loss. Changes in the reciprocal defects and scattering-to-extinction extrema were below 4.6e-14.

| Reduced case | GHz | Unknowns | Candidate physical | Candidate equilibrated | Candidate field vs dense |
|---|---:|---:|---:|---:|---:|
| Closed impedance | 2.75 | 2,090 | 1.08e-13 | 2.40e-14 | 2.36e-13 |
| Two strips | 3.5 | 2,092 | 1.71e-13 | 2.51e-14 | 4.78e-13 |
| Lossy magnetic | 1.6 | 2,118 | 1.23e-15 | 9.83e-14 | 7.13e-13 |
| Offset two-layer | 3 | 3,000 | 8.68e-14 | 5.58e-13 | 7.26e-12 |

The 3,000-unknown layered control deliberately repeats the earlier [skew750 case](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/results/audit.csv). Both field digests, mesh, dense reference and all three error maxima reproduced exactly. It counts once as a reproducibility control.

An early independent row probe used the open sheet equation on the closed shield and gave an invalid residual of about 0.168. The corrected probe asserts the solver's multi-region formulation on the shield and layered body. It passed calibration on 32 rows per polarization on all four reduced controls after fixing a stale audit hook between cases. These corrections affected only the external probe. No product solve or timing was discarded on this basis.

## Decision

Continue independent validation of the shared kernel. **Keep integration on hold.** The [older skew-body audit](https://github.com/14cole/20261028_GRIM/blob/ee0fe2611a708b0d39e4c443aba3db3097df2957/orchestration/evidence/records/claude/G2D-0041-v001-review.md) found a full-row equilibrated failure on a related 12k case. Neither full-size stock agreement nor this physical check resolves it. Next priorities are a full-row large material audit, repeated 15k–30k dielectric and magnetic timings, independent endpoint quadrature checks and a matched native Windows validation when that lane is released. No user-facing option is proposed.
