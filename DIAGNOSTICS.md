# Numerical diagnosis and resource limits

All peak examples below use one thread unless marked otherwise. [Channel rows](results/channels.csv) contain every limit, angle range and peak, including the four-thread observations. Row indices start at zero. Angle 360° is a separate delivered column.

## Identify the error source

Let `A` be the independently assembled stock dense operator, `H` the exact stored block representation from the corresponding compressed run, `x` its delivered column and `b` the common excitation. The residual splits as

`b − Ax = (b − Hx) + (H − A)x`.

The first term measures the residual on the retained system. The second measures the effect of the operator approximation on this solution. Each term below uses the same dense denominators as the full residual. These are vector contributions. Their maxima can occur at different angles and their norms do not add.

| Combined case | Channel | Full equilibrated | Retained term | Near block term | Far block term | Full misses |
|---|---|---:|---:|---:|---:|---:|
| ecc | VV | 5.513e−13 | 5.419e−13 | 1.388e−16 | 5.909e−14 | 0 |
| cyl768 | VV | 3.935e−12 | 2.783e−13 | 9.838e−17 | 3.915e−12 | 361 |
| cyl768 | HH | 1.364e−13 | 8.153e−17 | 1.354e−16 | 1.364e−13 | 0 |
| extreme | VV | 4.486e−11 | 9.423e−12 | 1.623e−16 | 4.273e−11 | 361 |
| extreme | HH | 1.195e−12 | 5.391e−16 | 1.696e−16 | 1.195e−12 | 239 |
| pebbles | HH | 1.493e−14 | 3.314e−17 | 5.180e−17 | 1.493e−14 | 0 |

The block terms come from [direct multiplication of coefficient differences](results/action.csv). Here *near* means the spatially near blocks within **each** method. Their discrepancy includes any difference between dense and compressed assembly on those entries. The four-arm comparison isolates the effect of enabling the native routines.

Across both budgets and all methods, 12,104 of 12,116 equilibrated misses had a far term above 1e−12. The 12 remaining observations were VV at 276°, 322° and 359° in stock and near-only `cyl384`, repeated at both budgets. Neither individual term exceeded 1e−12 on those 12. For example, stock at 276° had retained 3.562e−14 and operator 9.977e−13, with full error 1.003e−12.

For combined `extreme`, both retained and operator terms exceeded 1e−12 at every VV angle. The HH failures were confined to 0°–70°, 82°–125°, 175°–245°, 262°–303° and 350°–360°. The operator term exceeded 1e−12 on each, while the retained term stayed below 5.4e−16 throughout HH. These diagnostics neither recompute a corrected solution nor predict the effect of refactorization.

## What the sampled checks see

All 112 compressed factors passed the production gates. Each sampled 64 rows with seed 4100500. The largest recorded sampled backward error was 1.4592e−13. The operator gate is a separate normwise test at 1e−11. Its peak sampled physical and scaled values were 1.1120e−12 and 1.1143e−12. Neither gate bounds all equilibrated delivered columns.

The offline [row audit](results/rows.csv) covered 264,928 operator rows including repeats. Even using **all** rows, the largest physical `‖H−A‖∞/‖A‖∞` was 2.472e−12. Sampling density alone cannot explain the discrepancy. Row scale matters.

| Combined | Worst row relative to itself | Row ID | Row norm / largest row norm | Largest sampled row-relative diagnostic | Equilibrated misses |
|---|---:|---:|---:|---:|---:|
| cyl768 VV | 1.751e−10 | 2356 | 5.314e−5 | 6.517e−11 | 361 |
| extreme VV | 5.132e−10 | 2881 | 1.282e−5 | 2.383e−10 | 361 |
| extreme HH | 1.627e−11 | 2881 | 5.230e−4 | 7.525e−12 | 239 |

The worst row in each example was outside the validation sample. But the largest scaled operator contribution on `ecc` stock VV occurred **inside** the sample for 301 of 361 misses. Sample coverage and normalization both deserve attention.

For a check on the existing row-relative diagnostic, count one observation per case, arm and polarization at one thread. Of 22 observations with any full-row or field miss, 18 exceeded the existing diagnostic level of 1e−11. Four were missed, namely `extreme` HH with far and both, and `pebbles` HH with stock and near. Ten of 42 passing observations also exceeded it. A hard decision based only on this number would therefore both miss failures and reject passing results. No cutoff search was performed.

## Independent field and mesh checks

The largest physical backward error across all compressed observations was 1.7783e−13. The corresponding dense LU self-check maxima across all references were 5.947e−15 physical and 1.721e−15 equilibrated. Independent offline multiplication changed no classification. Its maximum absolute difference from the recorded audit was 4.305e−19 physical and 4.746e−19 equilibrated. The alternative evaluation of the operator term by direct block differences agreed within 8.198e−17 physical and 2.076e−17 equilibrated, with zero threshold crossings.

Field comparison uses the complex amplitude. The weakest dense magnitude was 0.003784 of its channel peak. All columns qualified for the additional dB and phase diagnostics at 1e−4. Maximum absolute differences across both budgets were 4.828e−8 dB and 5.340e−7 degrees. On `pebbles` the HH field failed at 242°–244° despite passing both backward errors. The dense HH condition estimate was about 120,054. The largest dense estimate, about 157,083, occurred on `extreme` VV. Conditioning gives context and cannot certify field accuracy.

For the concentric shell, a second implementation using boundary determinants agreed with the kit’s four-equation series at core 100 within 2.17e−14 in complex amplitude. Increasing the harmonic cutoff from 24 to 32 changed neither tested core value at displayed precision. [Series comparisons](results/series.csv) include every arm.

| Geometry | Dense VV max relative | Dense HH max relative | Combined VV | Combined HH |
|---|---:|---:|---:|---:|
| cyl384 | 2.97091e−4 | 3.36184e−4 | 2.97091e−4 | 3.36184e−4 |
| cyl768 | 7.42384e−5 | 8.45474e−5 | 7.42384e−5 | 8.45474e−5 |
| extreme | 8.28953e−5 | 7.51486e−5 | 8.28954e−5 | 7.51486e−5 |

Doubling the polygon resolution reduced the dense error by factors of 4.002 VV and 3.976 HH at core 100. The continuum discrepancy is much larger than the same-mesh solver differences. Two resolutions cannot certify convergence on arbitrary shapes. Core 400 had only one resolution. Only monostatic, same-polarization fields were available. The largest normalized 0°/360° difference among compressed fields was 2.141e−13. This checks periodicity only. A nontrivial reciprocity test would require additional incident and observation directions outside the release.

## Reproducibility, exceptions and cost

The [thread audit](results/thread-check.csv) found identical pass/fail sets on all repeated observations. Of 60 case, arm and polarization field arrays including dense, 28 were byte-identical. Peak normalized change was 2.566e−12 on dense `pebbles` HH. Both OpenBLAS libraries reported the requested one or four threads at first delivery and exit. All compressed factors chose one BLAS thread for their small inverse and solve products even when four were available.

The [Linux comparison](results/comparison.csv) agrees on the combined pass/fail totals per case. For stock, Windows versus Linux equilibrated counts were 82 versus 81 on `loss` and 181 versus 174 on `cyl384`. Stock field counts were 56 versus 26 on `cyl768` and 575 versus 604 on `extreme`. `pebbles` near-only had three Windows HH misses against four on Linux. Mesh hashes agreed on `notch`, `insert` and `pebbles`. The other five geometries use trigonometric construction and differ in mesh digest. Zero of the 128 matched Linux compressed batch RHS digests equaled Windows. The available hashes do not establish a cause. The Linux comparisons are between independent local dense audits, with no cross-platform substitution of arrays.

**Some peak errors increased.** On `ecc` the field maximum rose from 6.992e−11 stock to 7.076e−11 combined. On `pebbles` it increased from 1.133e−10 stock to 1.142e−10 near-only. Far alone gave 7.084e−12 there versus 8.216e−12 combined. Every one-thread combined failure was already present in stock.

One-thread storage below sums both final operator payloads. Coefficient requests count shared targets once. Ranks are maxima across the two polarizations. Arrows run from stock to combined.

| Case | Geometry queries | Coefficient requests | Max rank | Retained operator MiB |
|---|---:|---:|---:|---:|
| notch | 105 → 44 | 1,577,184 → 1,178,892 | 21 → 27 | 34.66 → 38.93 |
| insert | 73 → 17 | 3,010,160 → 2,625,729 | 51 → 45 | 74.15 → 79.51 |
| ecc | 49 → 15 | 2,194,520 → 2,187,645 | 43 → 35 | 59.85 → 64.69 |
| loss | 43 → 15 | 2,158,734 → 2,187,109 | 42 → 34 | 59.84 → 64.70 |
| cyl384 | 40 → 18 | 2,313,904 → 2,102,403 | 32 → 34 | 65.32 → 62.07 |
| cyl768 | 171 → 42 | 5,429,778 → 4,392,479 | 37 → 42 | 127.79 → 141.85 |
| extreme | 168 → 42 | 5,488,371 → 4,433,150 | 40 → 45 | 129.16 → 143.21 |
| pebbles | 171 → 44 | 7,549,368 → 4,768,855 | 52 → 56 | 164.80 → 168.33 |

Fewer queries came with higher retained storage in seven of eight cases and **more** coefficient requests on `loss`. The [factor table](results/factors.csv) gives inverse ranks and bytes, refinement counts, storage budgets and forecast observations. No forecast discount was applied.

| Method | Peak working set MiB | Peak process commitment MiB |
|---|---:|---:|
| Stock | 451.88 | 839.39 |
| Near | 447.21 | 834.93 |
| Far | 469.91 | 889.18 |
| Both | 467.03 | 885.46 |
| Dense with audits | 719.45 | 997.75 |

These are maxima across the observed set, including data capture. They are unsuitable for extrapolating a budget. [Process and solver times](results/runs.csv) and [stage times](results/stages.csv) are paired by case and thread budget. Each method ran once in fixed order with instrumentation. Dense included the four candidate audits. The 70 supervised intervals summed to 432.70 seconds, with 520.41 seconds of child CPU. Setup, pauses and offline analysis are outside those intervals. There is no speed estimate.
