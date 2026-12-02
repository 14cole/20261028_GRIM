# Windows native admission and field validation

The Dense change cut the 1–3 GHz airfoil sweep from 43.67 s to 34.34 s on one Windows runner, using three frequency workers in both versions. It reduced the work at 1 and 2 GHz in both complete 1–10 GHz comparisons. End-to-end time for those longer sweeps changed by +0.47% and −2.14%, so these data do not establish a repeatable improvement for 1–10 GHz.

## Complete runs

Every run used the distributed airfoil in inches, the actual Qt Run button, Standard Automatic mesh and backend, 181 monostatic angles and both polarizations. Each timing includes job launch, planning and result export. Alternating runs in a row used fresh processes on the same Windows Server 2025 x64 VM. Each row had its own VM with two physical cores and four logical CPUs. The traces confirm shipped native DLLs and three simultaneous frequency workers. The baseline was 63623b7, the timed product snapshot was 2db87e4, and the final product was e2cada0.

| Frequencies and order | Baseline seconds | Candidate seconds | Baseline peak tree RSS, GiB | Candidate peak tree RSS, GiB |
|---|---:|---:|---:|---:|
| 1–3 GHz, baseline/candidate/candidate/baseline | 41.69, 45.66 | 34.26, 34.42 | 1.218, 1.214 | 1.186, 1.183 |
| 1–10 GHz, baseline then candidate | 349.98 | 351.64 | 5.906 | 5.960 |
| 1–10 GHz, candidate then baseline | 429.44 | 420.25 | 5.906 | 5.903 |
| 1–10 GHz, final candidate on a separate VM | — | 388.44 | — | 6.404 |

At 1 and 2 GHz the width of the disk-backed Dense plan increased from 1 to all 181 incident angles. Total batch counts, including the other stages, fell from 364 to 4 per frequency. Peak plan estimates stayed at 905,828,616 and 988,490,872 bytes. In the first full pair, solver time at 1 and 2 GHz fell from 19.48 and 39.93 s to 9.25 and 19.37 s. In the reverse-order pair the times fell from 23.26 and 48.64 s to 11.59 and 22.59 s. The short sweep's first field appeared after 24.95–26.94 s on the baseline and 14.75–15.38 s on the candidate. On the full sweep, 9 GHz published first in every run.

All runs passed the mesh and field quality gates and used identical final meshes and backend selections at every frequency. At 1–8 GHz the published result used Dense and at 9–10 GHz it used hierarchical Compressed. No retries were recorded. The final product's worker instrumentation counted zero actual hierarchical-to-tile fallbacks. On the final run, geometry, solve fields and gates therefore did not depend on the intervening change for rebuilding a cached fallback estimate.

The acceptance statistic was the maximum absolute complex-field difference over angles divided by the corresponding baseline peak, separately per frequency and polarization. Within each timed full pair, 3,620 values agreed within 1.81e-14. The short ABBA's 1,086 values agreed within 1.81e-14. The final product's 3,620 values agreed with the two baseline runs within 3.45e-12 and 1.81e-14. This comparison checks preservation of previous fields. Independent physical accuracy was outside this study.

## Coverage and reproduction

All 50 checked-in product tests passed on the final Windows build, including pressure-limited real SciPy Dense LU solves and the Compressed worker reservation and fallback tests. The optional manual-mesh magnetic-strip Windows run stopped before retaining field output. Cross-platform tile-field evidence belongs to the separate Linux study. No physical 32 GiB Windows machine or foreground-responsiveness measurement was available.

Run `python cross_windows.py` in this directory with NumPy installed. It reopens all four archives, checks the saved complex arrays, audit axes, published frequencies, final panel counts and polynomial orders, and writes the per-frequency errors, timings, memory plans and archive hashes to `windows-cross.json`. The individual runs include the original solver field files, grant and publication event logs, and process-tree measurements. The study design is in `WINDOWS_PLAN.md`.

- Balanced run and native details: https://github.com/14cole/20261028_GRIM/actions/runs/46805097947
- Final exact-product numeric sweep: https://github.com/14cole/20261028_GRIM/actions/runs/46805834406
- Final exact-product Windows tests: https://github.com/14cole/20261028_GRIM/actions/runs/46806428689
