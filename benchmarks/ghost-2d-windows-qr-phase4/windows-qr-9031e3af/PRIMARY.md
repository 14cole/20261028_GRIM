# The original coating regression

[Report](README.md) · [Per-angle inspector](ANGLE-INSPECTOR.html) · [Method](METHOD.md) · [Channel records](results/accuracy.csv)

## Exact replay before patching

The old Windows campaign, a fresh reproduction at `1d5501c38f8ac1cfdad332112dba51587b389874`, and an untouched comparison at `9031e3af37857db4cd78c330b57722d0f03885a4` matched on every one of the 2,888 historical column records. These cover two fits, two polarizations, two thread counts and 361 directions. The tracked native DLL changed between the commits. Comparing the two original-driver exports directly still gives the same solution and field fingerprints. See [original](results/history/original-columns.csv.gz) and [current](results/history/baseline-columns.csv.gz).

The decisive test is agreement with independently assembled, identical-mesh dense LU on **every** returned column. The number and location of exceedances depend on the numerical path. No test requires an exact failure count on other platforms.

## Crossing fit and angular reconstruction

The table covers one 722-column trial per setting per budget, 1 GHz, P1, standard potential, 256 + 105. The two thread budgets give identical classifications. Maxima below use four threads. The [complete trials](tables/accuracy.md) include both budgets and all inactive paths. Physical and field limits pass in all nine cells.

| Fit | Angular path | E misses VV / HH | Peak physical | Peak E | Worst E angle | Peak field | Peak retained E |
|---|---|---:|---:|---:|---:|---:|---:|
| Standard | Off | 361 / 361 | 2.403e−13 | 4.247e−12 | 234° | 1.801e−11 | 7.775e−17 |
| Standard | Auto | 361 / 361 | 2.403e−13 | 8.292e−12 | 74° | 3.753e−11 | 4.165e−12 |
| Standard | Support | 361 / 361 | 2.403e−13 | 4.247e−12 | 234° | 1.801e−11 | 2.128e−16 |
| Tight | Off | 0 / 0 | 2.692e−14 | 2.700e−13 | 225° | 2.013e−12 | 7.838e−17 |
| Tight | Auto | 0 / 202 | 2.692e−14 | 4.419e−12 | 74° | 3.421e−11 | 4.165e−12 |
| Tight | Support | 0 / 0 | 2.693e−14 | 2.700e−13 | 225° | 2.011e−12 | 2.174e−16 |
| Weighted | Off | 0 / 0 | 6.177e−13 | 5.387e−13 | 205° | 4.461e−11 | 7.455e−17 |
| Weighted | Auto | 0 / 245 | 6.177e−13 | 4.616e−12 | 74° | 4.460e−11 | 4.165e−12 |
| Weighted | Support | 0 / 0 | 6.177e−13 | 5.387e−13 | 205° | 4.461e−11 | 2.210e−16 |

The E peak is in HH in every row. For tight ordinary auto, all 202 failures occur in the first batch. Weighted ordinary auto has 236 first-batch and nine second-batch HH failures. Both improved fits suppress the operator discrepancy sufficiently on this mesh when solving the original RHS directly. Angular reconstruction then becomes decisive. With standard fitting the operator error remains excessive even with compression off.

All 18 inactive controls delivered bit-identical meshes, RHS, coefficients, retained residuals and complex fields to their unmodified counterparts. Each comparison used a separately launched dense process for the patched campaign. Independent dense hashes and recomputed numeric arrays also matched. Some native sampled maxima varied with new stratified random rows. [Identity results](results/identity.csv) report these differences explicitly. No sample was forced to obtain a repeatable result.

## A short regression test

Use `coatLarge`, P1, 1 GHz, standard potential, directions **0°–31°** in order, both polarizations, and an angle batch size of **28**. This is a 32-direction public request. The first batch adds 13 vectors per channel. The four-column tail goes direct after an unsuccessful proposal. The native checks reject none of the 28 reconstructed columns. The independent LU comparison reveals the following HH failures.

| Total directions | Requested width | Ordinary tight | Ordinary weighted | Support, both fits |
|---:|---:|---:|---:|---:|
| 31 | 28 | 0 | 0 | 0 |
| 32 | 28 | 20 | 26 | 0 |
| 32 | 32 | 0 | 0 | 0 |
| 44 | 44 | 40 | 43 | 0 |

The split 32-direction result repeats at both thread budgets with worst angle 19°. Tight ordinary reaches 1.58e−12 and weighted ordinary 1.79e−12. Direct solves pass. The public code bypasses QR below 32 total directions and the 31-direction controls recorded zero QR calls. The unchanged boundary is important. The minimum applies to the public direction count for this fixed geometry.

After the initial setup in [reproduction](REPRODUCE.md), run this subset in isolation.

```powershell
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\first.json" --jobs smallQR4-t-auto smallQR4-t-qr smallQR4-w-auto smallQR4-w-qr smallQR4-w-off smallQR4-t-off smallQR4-lu
```

The reference process requires all six named source runs. Capture and LU arrays go into separate, named raw directories. [Short-trial records](tables/reduced.md) · [32 directions, four threads](results/subsets/columns/smallQR4-lu.csv.gz) · [32 directions, one thread](results/subsets/columns/smallQR1-lu.csv.gz)

## Where the HH error enters

A diagnostic replay captured the actual retained and new incident bases, solutions and reconstruction weights. It checked factor identity and version and matched each original result hash. The following values use the dense E denominator at **74° HH** and the norm of each component vector. They cannot be added as scalars.

| Tight fit, 4 threads | Ordinary auto | Support QR |
|---|---:|---:|
| Excitation representation | 4.16472e−12 | 1.60751e−16 |
| Portion on identically unexcited rows | 4.16455e−12 | 0 |
| Transported basis-solve residual | 5.86822e−17 | 5.98767e−17 |
| Arithmetic closure | 7.62440e−17 | 7.29906e−17 |
| Retained operator | 4.16476e−12 | 2.01429e−16 |
| Approximate versus dense operator | 2.55737e−13 | 2.55734e−13 |
| Original dense problem | 4.41853e−12 | 2.55736e−13 |

The first scaled excitation has 1,960 inactive rows. Scaling assigns these a divisor of 1. The median divisor for active HH rows is about 4.90e−4. Ordinary pivoted QR produces a basis with a maximum absolute entry 0.04446 on inactive rows. Small residuals from the scaled reconstruction consequently survive on rows with a very different physical scale. Over 99.99% of the representation term at this angle is on inactive rows. This explains why an acceptable scaled excitation error can coexist with an excessive dense equilibrated error.

The patched proposal eliminates those rows only for the current projected remainder. It restores zeros in the full basis before the existing reconstruction and acceptance checks. Each polarization adds 29 basis columns and then seven, as before. Each of the four proposals omits 1,960 rows, or 7,840 row occurrences in total. Actual lifted leakage is zero. All four batches are accepted with no complete retry. The effect is visible in [the replay vectors](results/attribution/columns.csv.gz), [masks](results/attribution/masks.csv) and [LAPACK input dimensions](results/qr.csv.gz).

**A retained check would still miss failures.** For ordinary auto, 170 HH columns exceeded the retained E limit at each fit. The dense audit found 202 tight and 245 weighted failures. A retained-only criterion would have let 32 and 75 failing columns through respectively. At standard fitting the operator term alone already exceeds the limit. This matters for any proposed automatic acceptance rule.

## Operator cost on this fixture

| Fit with support QR | Max rank | Shared coefficient requests | Query calls | Operator MiB | Inverse MiB | Max inverse rank |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 38 | 11,491,115 | 364 | 248.31 | 115.39 | 77 |
| Tight | 118 | 20,863,438 | 478 | 277.52 | 115.39 | 77 |
| Weighted | 40 | 12,041,256 | 397 | 252.21 | 115.39 | 77 |

Weighted uses 42.3% fewer coefficient requests than tight and saves 25.31 MiB of retained operator storage here. It requests 4.8% more coefficients than standard. Its maximum physical and field errors are appreciably larger than tight. Those are real accuracy trade-offs even on a passing case. Process peaks include temporary workspace and may move differently. Only the clean matched process comparisons establish elapsed-time cost.

## Independent reading of the Linux kit

The two source blobs were fetched from [the owner's evidence branch at the supplied commit](https://github.com/14cole/20261028_GRIM/tree/9253e580a9db8fccbd4b1fd1bb369d9631de5c24/benchmarks/ghost-2d-windows-fit-9031e3af). Archive validation and a byte-for-byte comparison bind the candidate checkout to the supplied standalone patch. The independent Windows harness never invokes the Linux study scripts.

Reprocessing the kit's numerical arrays gives the reported Linux E counts in the order standard auto, tight auto, weighted auto, tight support and weighted support. The sequence is **722, 28, 47, 0, 0**. On Windows it is **722, 202, 245, 0, 0**. The Linux peak for ordinary tight is at 317°, in the second batch, while the Windows peak occurs at 74°, in the first. Both platforms support the improvement in the central case.

The six source descriptions, segment settings and canonical hashes agree. The supplied Linux arm used one solver thread with a two-thread dense reference. The primary Windows runs use matching one or four thread budgets for the solve and dense reference. Dense fields differ across the platforms by at most 1.52e−13 of the corresponding Windows peak. Under weighted support, the cross-platform VV difference reaches 4.35e−11. Weighted operator maximum rank and coefficient requests differ across platforms, 39 and 12,345,889 on Linux versus 40 and 12,041,256 on Windows. The comparison cannot identify one OS, compiler or kernel choice as the cause.

The supplied timing files contain two matched pairs against each control. Recomputing the ratios of arithmetic means separately gives +8.495% against standard automatic and −41.629% against tight with support QR. Their two weighted means are 27.147 s and 26.580 s. The Windows timing estimates use a separate dataset. [Kit accuracy](results/kit/accuracy.csv) · [Cross-platform fields](results/kit/platforms.csv) · [Kit timings](results/kit/timing.csv)
