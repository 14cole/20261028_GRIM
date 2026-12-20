# G2D-0004 · Fine dielectric cylinder

**Exploratory Linux result.** Direct flux controlled the rank in this experiment. Increasing relative row weights controlled the missed residuals. The clipped sampling cutoff was unnecessary on this mesh. No production or automatic change follows. [Eight cells and field digests](ablation.csv)

## Design

Main [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) plus research overlays 01 for support QR/correction and 06 for the extra weighted multi-interface correction. Q is a weighted experiment. It is not shipping main. Change three factors at fixed double precision, same mesh and fit seed 28.

- Flux evaluates the smooth separated interaction on complete linear hats on closed dielectric interfaces, including TYPE 5 where eligible. Retain the wavenumber, orientation and support screens. This run used a measurement hook on known homogeneous loops. The guarded 08 research patch additionally checks the per-loop segment type and material flags.
- With clipping, use 0.25 of list tolerance for the paired-density cross fit when the list height reaches min(floor(N/8), tallest far list). Otherwise keep the original budget of 0.5. At this size the original height threshold 1,280 exceeds the tallest list of 640. Keep final SVD allowances and all release checks fixed.
- Row power two multiplies the already weighted rows by their relative weight one further time. Columns keep power one.

Use a 1 GHz two-region cylinder in air with radii 0.10 and 0.045 m, 2,560 straight sides each, P1, 10,240 unknowns, shell relative permittivity 3.4 − 0.08i, core 400, unit relative permeability. Automatic RHS, weighted CPU H-matrix, one BLAS and assembly thread, 361 azimuths including 0° and 360°, VV and HH. Linux x86-64, four CPU quota, 16 GiB limit, Python 3.13, NumPy 2.4.6 and SciPy 1.17.1. No Windows execution. The primary evidence is rank, requests and strict checks. Run times in the CSV are observations, one run per cell, with varying contention.

| Case | Flux | Clip | Row power | Rank | Requests M | Scaled misses / 722 |
|---|---|---|---:|---:|---:|---:|
| Q | off | off | 1 | 332 | 55.14 | 361 |
| Z | off | on | 1 | 331 | 61.74 | 361 |
| F | on | off | 1 | 45 | 22.08 | 361 |
| J | on | on | 1 | 45 | 22.69 | 361 |
| A | off | off | 2 | 333 | 58.29 | 0 |
| B | off | on | 2 | 333 | 65.67 | 0 |
| C | on | off | 2 | 47 | 22.67 | 0 |
| U | on | on | 2 | 47 | 23.24 | 0 |

Q, Z, F and J are earlier controls. A, B, C and U were run in this investigation, totaling 2,888 newly audited columns. All four passed every gate. Physical and equilibrated residuals use every row of a freshly assembled dense matrix. The direct-RHS dense reference reproduces the earlier field digest, and U reproduced its earlier compressed fields exactly. Counts in the CSV are per output, requests count a shared query once and storage sums the two operators in MiB. RSS is per-process peak MiB. All eight cells passed 1e−10 peak-normalized complex field comparison, including four with unacceptable residuals. Independent cylinder series errors were approximately 7.449e−6 VV and 6.788e−6 HH in every cell, consistent with the polygon discretization dominating the differences.

C used 2.46% fewer coefficient evaluations than U. Its field discrepancy was larger, 1.55e−11 vs 1.09e−11, still within the unchanged criterion. The two have similar storage. A separate two-repeat timing study on this case measured 52.30 s and 1,051 MiB median for U versus 86.55 s and 1,812 MiB for an accurate non-flux alternative using row power 1.5. These are local experimental observations. No speedup against main or arbitrary geometry is established.

## Provenance and review scope

The summary is public engineering evidence. The research overlays remain outside the coordination branch. The digests below identify the exact local inputs. No product PR implements this entire combination. Review the arithmetic and inference independently. Full executable replication awaits sanitized research source publication under separate authority.

| Input | SHA-256 |
|---|---|
| Geometry snapshot | d99a207f9135366c2159fd1e682b852ed171fd899711f00e54fa6512575b4be9 |
| Dense fields | 07ac359f003e358c6a3f332f02f1bd66f4cc4170466f5bf7d5e13e33ec4de3be |
| 01 | adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c |
| 06 | 2576b11228b916c2c0af1af88c3c9a5ee226296468c025db4eecaf468fa2ca71 |
| 08 comparator | 9d2a28c0b83114fbdc6549e1d26d5417f9bb9e919f83f28414890ce2f8c3896d |
| Measurement driver | 732520025a1dbeaa28baba1c847bfdf7773dfddf12912bfcc611d9162a566618 |
| Weight hook | 1ef2b723dfc370c69336b6a9c26b70e2c38aa496162a89b8af7a84816b33ad03 |
| Eligibility and cutoff hooks | e7478356f791a9d47be459aeba1b64babe4b152fa3c5e3775090b21938cd54a7 |
