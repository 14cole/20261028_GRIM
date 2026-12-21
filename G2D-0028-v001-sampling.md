# G2D-0028 · One unsampled HH equation caused 48 misses

Cloud Linux investigation · 21 December 2026 · [Measurements](G2D-0028-v001-sampling.csv) · [Input kit](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5) · [Independent starting observation](https://github.com/14cole/20261028_GRIM/blob/fbfd0a4db4f5076480a56da6475dd81a0974c545/orchestration/evidence/records/claude/G2D-0023-v001-review.md)

**Keep the release hold.** The missed equation came from the compressed operator. Another solve on that matrix preserved all 48 misses. A tighter matrix fit cleared this fixture at higher cost. An intermediate fit moved the failing equation. A rule tied to a particular row, angle or fixture would fail to generalize.

## Case and controls

Use main 9031e3af37857db4cd78c330b57722d0f03885a4 with correction.patch then consistency.patch from the input kit, unchanged. No G2D-0027 hardening in this study. Use the kit's coatSkew.json, P3, 1 GHz, 4,500 unknowns, four threads, both polarizations, 361 angles and weighted hierarchical compression. Reference is direct dense LU on the identical mesh with direct RHS. Reference fields were byte-identical across 128- and 27-column batches. This measures numerical error at fixed discretization. It does not measure physical mesh convergence.

For each delivered column and polarization let A be the dense matrix, H the compressed operator, b the original excitation and x the returned solution. Compare b−Ax, b−Hx and their difference (H−A)x in the infinity norm. Divide each by the same dense denominator ‖A‖∞ ‖x‖∞ + ‖b‖∞. Evaluate the original equilibrated measure separately with A. Reference values played no role during the solution. The reported maxima need not occur in the same column. The sample-only comparison uses the dense denominator restricted to the residual entries at the selected rows. It does not duplicate the solver's internal norm estimation.

| Arm | HH physical maximum | Max retained contribution | Max matrix contribution | HH misses / 361 | Worst channel field error |
|---|---:|---:|---:|---:|---:|
| Recorded draw | 1.042e−12 | 3.40e−16 | 1.042e−12 | 48 | 7.49e−11 |
| Seed 777 | 1.042e−12 | 3.40e−16 | 1.042e−12 | 48 | 7.49e−11 |
| Direct RHS, 256 columns | 1.042e−12 | 3.00e−16 | 1.042e−12 | 48 | 7.49e−11 |
| Correct each retained solve | 1.042e−12 | 3.15e−16 | 1.042e−12 | 48 | 7.49e−11 |
| HH fit 5e−13 | 1.028e−12 | 3.12e−16 | 1.028e−12 | 38 | 6.63e−11 |
| Both fits 1e−13 | 1.592e−14 | 3.37e−16 | 1.591e−14 | 0 | 9.75e−13 |

All six compressed audits passed the product gate, all 4,332 equilibrated comparisons and the 1e−10 peak-normalized field comparison. The independent all-row physical check above uses 1e−12. No VV misses. Condition estimate about 22,778. No sample below −80 dB. The starting HH field difference from dense was 8.21e−12, so these are residual violations with a small field effect on this fixture.

## Localization

The default 1e−12 fit had a single offending zero-based equation, row 2819, at 172° through 219° inclusive, peaking at 205°. The same 64 validation rows were used by both polarizations. With the recorded draw and seed 777 the maximum physical error on those rows was 6.82e−13 and 4.08e−13. In the HH-only half-tolerance control the single failing equation became 2833 from 180° through 217°. This also affected VV through the shared construction. Its HH field error rose to 2.74e−11 despite fewer misses.

Holding the fitted operator and returned columns fixed, reselect validation rows with the existing stratified routine at draws 1 through 2,048. At sample sizes 64, 128 and 256, the original offending row was covered in 19, 50 and 119 draws. For row 2833 the counts were 31, 69 and 105. These are row inclusion frequencies only. Rebuilding under new draws, scaled tests and changes to the solver trajectory could produce different acceptance decisions.

## Cost and limitations

Fresh Linux processes, Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Serial solver-only timing without observation buffers in original, half, half, original order. Median wall 21.56 versus 20.95 seconds, ranges 21.24–21.87 and 20.93–20.96. Median process peak 422 versus 418 MiB. Both timing pairs matched their own audited fields byte for byte. No speedup claim on two pairs. HH maximum rank rose 36 → 38, combined retained bytes 153.63 → 154.77 MiB, shared request count 7.75 → 8.10 million. The both-tight audit took 31.89 versus 22.06 seconds for the corresponding baseline observation, one run each with capture overhead. This is a cost warning, not a timing estimate for deployment.

The initial audit driver reused the name peak for both process RSS and maximum residual. Invalid memory values were excluded from the linked data. The follow-up driver separated those variables before measuring both timing pairs. The CSV distinguishes audits and uninstrumented timing. The requests column uses the first channel's shared count once. Blank entries mean unmeasured or excluded.

**Decision.** Reject a correction-only remedy and a fixed-row remedy. Keep current gates, defaults and memory protections. Before any proposal, test a selection rule using independent operator information on held-out meshes and include a high-contrast failure search. Joint correction and tighter fitting remain research only. No new accuracy switch.

CSV SHA-256 8cf56768367f9db714dd00c4859bb6fdd04dd481c4a0182ba176a9afa76e2ba2
