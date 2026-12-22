# GHOST 2D · RC1 qualification · G2D-0073

**Advance to independent review and native Windows qualification. Keep main unchanged.** This report covers one Linux build. The separate Windows 0070 series and the condition-scaling experiment use other revisions.

[Main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) · [RC1 bd2e6563](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) · [Diff](https://github.com/14cole/20261028_GRIM/compare/9031e3af37857db4cd78c330b57722d0f03885a4...bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) · [Reproduce](REPRODUCE.md) · [Compact measurements](q/results)

## What changed

The [0071 safeguards](https://github.com/14cole/20261028_GRIM/commit/343cca17877da8d333f1c599ef6a04941b8dbd8b) and [0072 assembly work](https://github.com/14cole/20261028_GRIM/commit/5c5c378061d3f24722961950123d0bfdc8fc8a18) now run directly from one checkout. The benchmark uses matching binaries from each revision without prototype injection.

- Near-field P1 integration uses bounded native quadrature for touching, separated and subdivided panels. Unsupported inputs retain the old path. The far kernel optimizes single-layer contractions.
- Eligible distant interactions use nested interpolation from cylindrical waves. Selected transmission operators share dormant partner data with checks on restoration. Capacity, projection and unsupported cases retain alternate routes.
- Weak interface equations receive extra protection in the fit and solve, including the case where a PEC boundary is also present. Checked correction and retry behavior cover the fallback path. The external accuracy criteria remain identical.
- No added user option, frequency worker revision, new condition estimator, relaxed limits or forecast reduction. Existing draft PRs stay independent. To revert the evaluation select the pinned main checkout with its original native files. Never mix libraries across builds.

## End-to-end timing

Linux x86-64, Xeon Platinum 8573C, four available CPUs and a 16 GiB container. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Single-worker P1, 1,331–2,127 unknowns, 361 azimuths, VV and HH. Three alternating pairs on each geometry and policy. Each time includes child startup and result capture. The totals add medians across distinct requests. They do not represent a continuous sweep or a large desktop simulation.

| Mode | Main s | RC1 s | Elapsed saved | Cases faster | Pairs faster | Median peak RSS change |
|---|---:|---:|---:|---:|---:|---:|
| Automatic | 108.43 | 91.13 | 15.95% | 16/16 | 48/48 | -0.51% |
| Compressed | 154.11 | 118.60 | 23.04% | 16/16 | 48/48 | -4.01% |

Automatic chose dense on all 16. Forced compression used hierarchical solves on all 16. Assembly time fell 37.2% and 39.1% respectively by summed medians. Per-case compressed factorization time rose by a median 4.4%. The median change in geometry coefficient requests was −25.6%. The reported retained operator size grew in 15 cases, median +10.3% and maximum +23.4% on magnet. Compressed process peaks ranged from −8.7% to +3.4%. Retained bytes, RSS and concurrent Windows commit are different measures. No admission changes are justified.

| Family | Geometry | Automatic s main → RC1 | Compressed s main → RC1 | Compressed RSS MiB main → RC1 |
|---|---|---:|---:|---:|
| PEC | notch | 7.89 → 6.87 | 9.19 → 7.24 | 198.79 → 205.55 |
| PEC | fin | 6.97 → 5.77 | 8.37 → 6.06 | 217.44 → 223.54 |
| Impedance | shield | 7.79 → 6.71 | 8.72 → 6.82 | 189.81 → 189.51 |
| Impedance | lip | 4.93 → 4.34 | 6.75 → 5.32 | 182.16 → 181.02 |
| Sheet | ramp | 6.71 → 5.65 | 7.68 → 5.75 | 158.65 → 148.30 |
| Sheet | strips | 4.52 → 3.91 | 6.06 → 4.59 | 157.86 → 150.52 |
| Dielectric / magnetic | prism | 7.45 → 5.98 | 9.50 → 7.66 | 222.11 → 211.37 |
| Dielectric / magnetic | magnet | 4.92 → 4.04 | 7.25 → 5.98 | 222.67 → 210.68 |
| Coating | foil | 7.95 → 7.09 | 11.68 → 9.68 | 196.44 → 183.62 |
| Coating | backed | 5.00 → 4.23 | 8.32 → 6.53 | 197.99 → 193.04 |
| Nested | offset | 7.21 → 5.71 | 11.40 → 9.29 | 247.74 → 239.39 |
| Nested | insert | 5.11 → 4.11 | 8.41 → 6.57 | 237.23 → 219.27 |
| Separated or close bodies | gap | 7.89 → 6.51 | 14.09 → 10.94 | 249.59 → 227.95 |
| Separated or close bodies | islands | 5.47 → 4.72 | 8.08 → 6.66 | 227.68 → 216.84 |
| Sheet and body | bridge | 10.54 → 8.70 | 16.37 → 11.55 | 199.66 → 203.35 |
| Sheet and body | loose | 8.08 → 6.79 | 12.24 → 7.96 | 193.88 → 198.40 |

All 192 timed runs passed the same-mesh field comparison. Repeat field digests were constant within each arm. Airfoil is one case, at its fixture frequency. No full 1–10 GHz desktop timing is implied. See [paired medians](q/results/pairs.csv) and [individual runs](q/results/timings.csv).

## Continuous asymmetric requests

One direct Automatic request per child, 1, 2 and 3 GHz, 361 azimuths per frequency. Each geometry has a second block with reversed pair order. The second block was added because the first shared CPUs with other validation work. Both blocks are retained. Times below are fresh-process medians of three. Treat sweep timing as indicative. These dense selections do not exercise parallel desktop scheduling.

| Geometry | Block | Main s | RC1 s | Saved | RC1 worst field |
|---|---|---:|---:|---:|---:|
| duet | initial | 11.64 | 9.97 | 14.3% | 2.33e-12 |
| duet | reversed | 13.46 | 11.86 | 11.9% | 2.33e-12 |
| mantle | initial | 25.13 | 18.15 | 27.7% | 1.5e-12 |
| mantle | reversed | 17.27 | 15.43 | 10.7% | 1.5e-12 |

Duet uses two unequal lossy and magnetic bodies. Mantle has a slanted coating and offset impedance backing. Each frequency also has a separate forced-compression audit against main dense LU, including 6 GHz at 5,436 and 5,046 unknowns. See [initial](q/results/sweeps.csv) and [reverse-order block](q/results/repeats.csv).

## Accuracy against dense LU on the identical mesh

Checks use the original dense matrix on all rows. Per arm, 722 columns per audit. Miss counts for physical, equilibrated and field criteria are separate and can overlap. Limits are 1e−12, 1e−12 and 1e−10 of the channel peak. Across all groups, 68 paired audits cover 49,096 columns per arm, including repeats. RC1 cleared all three criteria throughout. The 36-case core includes the timed panel plus multilayer, magnetic, lossy, high-contrast, offset, PEC-adjacent, P2/P3, analytic and other asymmetric cases. Additional rows include repeats and alternate solver paths.

| Audit | Cases | Main misses P / E / F | RC1 misses P / E / F | Worst RC1 P / E / F |
|---|---:|---:|---:|---|
| Core | 36 | 0 / 5934 / 2113 | 0 / 0 / 0 | 6.88e-14 / 5.42e-13 / 7.08e-11 |
| Projection enabled | 6 | 0 / 3442 / 1777 | 0 / 0 / 0 | 2.17e-15 / 1.01e-13 / 1.47e-11 |
| Forced tiles | 6 | 0 / 1221 / 570 | 0 / 0 / 0 | 1.82e-16 / 9.1e-15 / 3.65e-12 |
| Four threads requested | 6 | 0 / 1444 / 722 | 0 / 0 / 0 | 2.94e-14 / 1.61e-13 / 1.23e-11 |
| Frequency transfers | 8 | 0 / 0 / 90 | 0 / 0 / 0 | 3.31e-14 / 2.2e-14 / 4.04e-11 |
| Alternate seed 1 | 3 | 0 / 1556 / 361 | 0 / 0 / 0 | 5.01e-15 / 5.42e-13 / 7.07e-11 |
| Alternate seed 2 | 3 | 0 / 1555 / 361 | 0 / 0 / 0 | 5.01e-15 / 5.42e-13 / 7.07e-11 |

The largest core RC1 field discrepancy was 7.08e−11 on the eccentric high-contrast case, relatively near the 1e−10 target. Some individual errors rose while staying inside limits. Both the near-conductor case and the skewed high-contrast case had 361 field misses on main and zero in RC1, including projection enabled. All-row audit success does not turn a production sample into an all-row certificate. [Complete audit rows](q/results/audits.csv)

## Physical and failure checks

- [Cylinder convergence](q/results/convergence.csv) · Doubling the polygon from 192 to 384 and 768 sides reduced the two polarizations’ error by roughly four each time. At 768 sides, RC1 differed from the analytical solution by 7.42e−5 VV and 8.45e−5 HH. Mesh error remains material even with close agreement between solvers.
- [Bistatic](q/results/physics.csv) · Eight families, 138,240 complex samples. Maximum field discrepancy 5.58e−13. Changes in reciprocity defect and scattering-to-extinction extrema were at most 1.18e−13 and 9.65e−14. These deltas measure agreement with the dense reference. Absolute conservation error also depends on discretization.
- [Deep nulls](q/results/nulls.csv) · 603 of 15,176 complex samples below −80 dB. Maximum peak-normalized difference there was 6.45e−14 or less. At and above the cutoff the maxima were below 4.8e−9 dB and 2.94e−8 degrees. No accuracy policy change.
- [Kernels](q/results/checks.json) · All 630 matched far inputs bit-identical, including four-thread replay. Of 768 adaptive inputs five took the fallback. Sixty checks against independent 64-point Hankel quadrature differed by at most 3.66e−15. [Manifests](q/results/manifests.json) cover eight binary/source pairs and 58 declared exports across two platforms. Windows binaries were inspected only.
- [Pressure and recovery](q/results/resources.csv) · The 0.01 GiB plan was refused before nested construction. A forced storage rejection recovered on checked tiles within 1.01e−13. Injected cancellation propagated. These controlled cases do not reproduce an OS process kill.
- [Suites](q/results/suite.csv) · Main, RC1 and RC1 with projection enabled each passed 188 tests. Suite times include unrelated CPU contention. Use the paired tables for performance.

## Release hold

Obtain independent source and numerical review on this SHA, including transmission fallback, peak accounting, near-threshold eccentric cases and native portability. Schedule a separate Windows validation only after G2D-0070 finishes. Include desktop Automatic, controlled P1, higher order, broadband and concurrent memory. This Linux run stops at 5,436 unknowns, one host and bounded, deliberately varied cases. It cannot establish behavior on every geometry or a 30k problem. No merge or deployment authorized.
